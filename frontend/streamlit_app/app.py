"""Multi-page Streamlit Web Application: Tashkent Real Estate Price Predictor."""

from __future__ import annotations

import os
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from frontend.streamlit_app.api_client import BackendClientError, RealEstateAPIClient
from frontend.streamlit_app.data_views import load_json_report
from frontend.streamlit_app.styles import CUSTOM_CSS
from src.config import TASHKENT_DISTRICTS, TASHKENT_LAT_BOUNDS, TASHKENT_LON_BOUNDS


def _validate_client_form(
    *,
    area: float,
    rooms: int,
    floor: int,
    total_floors: int,
    property_type: str,
    use_coords: bool,
    lat: float,
    lon: float,
) -> list[str]:
    errors: list[str] = []
    if area < 10.0 or area > 1500.0:
        errors.append("Property area must be between 10 m² and 1,500 m².")
    if rooms < 1 or rooms > 15:
        errors.append("Number of rooms must be between 1 and 15.")
    if area / max(rooms, 1) < 6.0:
        errors.append(f"Area ({area:.1f} m²) is too small for {rooms} rooms (< 6 m²/room).")
    if property_type == "Apartment" and floor > total_floors:
        errors.append(f"Floor ({floor}) cannot exceed total building floors ({total_floors}).")
    if use_coords:
        if not (TASHKENT_LAT_BOUNDS[0] <= lat <= TASHKENT_LAT_BOUNDS[1]):
            errors.append(f"Latitude must lie inside Tashkent bounds {TASHKENT_LAT_BOUNDS}.")
        if not (TASHKENT_LON_BOUNDS[0] <= lon <= TASHKENT_LON_BOUNDS[1]):
            errors.append(f"Longitude must lie inside Tashkent bounds {TASHKENT_LON_BOUNDS}.")
    return errors


def render_home_page(client: RealEstateAPIClient, eda: dict[str, Any], health: dict[str, Any]) -> None:
    st.markdown(
        """
        <div class="hero-card">
            <h1>Tashkent Real Estate Price Predictor</h1>
            <p>Calibrated Machine Learning valuation, spatial market analytics, and TreeSHAP explainability for residential properties across all 12 districts of Tashkent, Uzbekistan.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    total_rec = eda.get("total_records", 1995)
    unique_grp = eda.get("unique_property_groups", 1765)
    med_price = eda.get("median_price_usd", 89870)
    med_ppsqm = eda.get("median_price_per_sqm_usd", 1472)

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(
        f'<div class="kpi-box"><div class="kpi-label">Validated Listings</div>'
        f'<div class="kpi-value">{total_rec:,}</div>'
        f'<div class="kpi-sub">{unique_grp:,} unique property clusters</div></div>',
        unsafe_allow_html=True,
    )
    c2.markdown(
        '<div class="kpi-box"><div class="kpi-label">City Coverage</div>'
        '<div class="kpi-value">12 / 12</div>'
        '<div class="kpi-sub">All Tashkent tumanlar</div></div>',
        unsafe_allow_html=True,
    )
    c3.markdown(
        f'<div class="kpi-box"><div class="kpi-label">Market Median Price</div>'
        f'<div class="kpi-value">${med_price:,.0f}</div>'
        f'<div class="kpi-sub">Median ${med_ppsqm:,.0f} / m²</div></div>',
        unsafe_allow_html=True,
    )
    api_label = "Online" if health.get("model_available") else "Offline"
    ver_label = f"Model v{health.get('model_version')}" if health.get("model_version") else "Start FastAPI backend"
    c4.markdown(
        f'<div class="kpi-box"><div class="kpi-label">Backend API Status</div>'
        f'<div class="kpi-value">{api_label}</div>'
        f'<div class="kpi-sub">{ver_label}</div></div>',
        unsafe_allow_html=True,
    )

    st.markdown("### How the Valuation Engine Works")
    col_a, col_b, col_c = st.columns(3)
    with col_a:
        st.markdown(
            "**1. Verified Tashkent Market Data**\n\n"
            "Trained on 1,995 legally collected, deduplicated residential listings across Tashkent "
            "with official Central Bank of Uzbekistan USD/UZS conversion and strict leakage controls."
        )
    with col_b:
        st.markdown(
            "**2. Spatial & Structural GBDT**\n\n"
            "Combines 27 domain features — floorplate geometry, radial distance & directional bearing "
            "from Amir Temur Square, building market type, and renovation condition."
        )
    with col_c:
        st.markdown(
            "**3. Conformal Intervals & TreeSHAP**\n\n"
            "Delivers calibrated 80% and 90% split-conformal prediction intervals, $k$-NN feature-density "
            "reliability scoring, and property-specific TreeSHAP drivers."
        )

    st.markdown("### Supported Tashkent Administrative Districts")
    if eda.get("district_summary"):
        dist_df = pd.DataFrame(eda["district_summary"]).rename(
            columns={
                "district": "District",
                "count": "Listings",
                "median_price_usd": "Median Price ($ USD)",
                "median_ppsqm_usd": "Median $/m²",
                "median_area_sqm": "Median Area (m²)",
            }
        )
        st.dataframe(
            dist_df[["District", "Listings", "Median Price ($ USD)", "Median $/m²", "Median Area (m²)"]],
            use_container_width=True,
            hide_index=True,
        )

    if health.get("model_available"):
        try:
            info = client.get_model_info()
            with st.expander("Active Production Model Specification", expanded=False):
                st.json(
                    {
                        "model_name": info["model_name"],
                        "model_version": info["model_version"],
                        "dataset_version": info["dataset_version"],
                        "exchange_rate": info["exchange_rate"],
                        "locked_test_metrics": info["evaluation_metadata"]["test_metrics"],
                    }
                )
        except BackendClientError:
            pass


def render_predictor_page(client: RealEstateAPIClient, eda: dict[str, Any]) -> None:
    st.header("Residential Property Price Predictor")
    st.caption(
        "Enter property characteristics below to request a live valuation, calibrated conformal range, "
        "and local TreeSHAP factor breakdown from the FastAPI inference service."
    )

    try:
        districts = client.get_districts()
    except BackendClientError:
        districts = list(TASHKENT_DISTRICTS)

    left, right = st.columns([1.05, 1.25], gap="large")

    with left:
        with st.form("property_prediction_form"):
            st.subheader("Property Specifications")
            f1, f2 = st.columns(2)
            with f1:
                district = st.selectbox(
                    "District (Tuman)",
                    options=districts,
                    index=districts.index("Chilonzor") if "Chilonzor" in districts else 0,
                )
                property_type = st.selectbox(
                    "Property Type",
                    options=["Apartment", "House", "Townhouse"],
                    index=0,
                )
                building_type = st.selectbox(
                    "Building Market",
                    options=["New building", "Secondary", "Unknown"],
                    index=0,
                )
                condition = st.selectbox(
                    "Renovation Condition",
                    options=[
                        "Euro / Modern",
                        "Cosmetic / Good",
                        "Shell / Rough finish",
                        "Needs renovation",
                        "Unknown",
                    ],
                    index=0,
                )
            with f2:
                area = st.number_input(
                    "Total Area (m²)",
                    min_value=10.0,
                    max_value=1500.0,
                    value=75.0,
                    step=1.0,
                )
                rooms = st.number_input(
                    "Number of Rooms",
                    min_value=1,
                    max_value=15,
                    value=3,
                    step=1,
                )
                floor = st.number_input(
                    "Floor Number",
                    min_value=1,
                    max_value=55,
                    value=4,
                    step=1,
                )
                total_floors = st.number_input(
                    "Total Building Floors",
                    min_value=1,
                    max_value=55,
                    value=9,
                    step=1,
                )

            use_coords = st.checkbox("Provide exact GPS coordinates (optional)", value=False)
            lat_col, lon_col = st.columns(2)
            with lat_col:
                lat_val = st.number_input(
                    "Latitude (°N)",
                    min_value=41.15,
                    max_value=41.45,
                    value=41.2850,
                    step=0.001,
                    format="%.5f",
                    disabled=not use_coords,
                )
            with lon_col:
                lon_val = st.number_input(
                    "Longitude (°E)",
                    min_value=69.10,
                    max_value=69.48,
                    value=69.2050,
                    step=0.001,
                    format="%.5f",
                    disabled=not use_coords,
                )

            submitted = st.form_submit_button("Estimate Market Value", type="primary", use_container_width=True)

    with right:
        st.subheader("Valuation Output")
        if not submitted:
            st.info(
                "Configure property parameters on the left and click **Estimate Market Value** "
                "to compute live USD & UZS estimates."
            )
            return

        form_errors = _validate_client_form(
            area=float(area),
            rooms=int(rooms),
            floor=int(floor),
            total_floors=int(total_floors),
            property_type=property_type,
            use_coords=use_coords,
            lat=float(lat_val),
            lon=float(lon_val),
        )
        if form_errors:
            for err in form_errors:
                st.error(err)
            return

        payload: dict[str, Any] = {
            "area": float(area),
            "rooms": int(rooms),
            "district": district,
            "floor": int(floor) if property_type == "Apartment" else None,
            "total_floors": int(total_floors),
            "building_type": building_type,
            "property_type": property_type,
            "condition": condition,
            "latitude": float(lat_val) if use_coords else None,
            "longitude": float(lon_val) if use_coords else None,
        }

        with st.spinner("Querying FastAPI inference service..."):
            try:
                result = client.predict(payload)
            except BackendClientError as exc:
                st.error(str(exc))
                if exc.details:
                    st.json(exc.details)
                return

        usd_p = result["estimated_price_usd"]
        uzs_p = result["estimated_price_uzs"]
        pps_usd = result["price_per_sqm_usd"]
        pps_uzs = result["price_per_sqm_uzs"]
        fx = result["exchange_rate"]
        i80 = result["prediction_interval_80_usd"]
        i90 = result["prediction_interval_90_usd"]
        rel = result["reliability"]

        m1, m2 = st.columns(2)
        m1.metric("Estimated Price (USD)", f"${usd_p:,.0f}", f"${pps_usd:,.0f} / m²", delta_color="off")
        uzs_short = f"{uzs_p / 1e9:.3f}B UZS" if uzs_p >= 1e9 else f"{uzs_p / 1e6:.1f}M UZS"
        m2.metric("Estimated Price (UZS)", uzs_short, f"{pps_uzs / 1e6:.2f}M UZS / m²", delta_color="off")
        st.caption(
            f"Exact UZS equivalent: {uzs_p:,.0f} so'm | Official {fx['source']} rate: "
            f"1 USD = {fx['usd_to_uzs']:,.2f} UZS ({fx['official_date']}) | Model: {result['model_name']} v{result['model_version']}"
        )

        lvl = rel["reliability_level"]
        badge_cls = "badge-high" if lvl == "High" else ("badge-moderate" if lvl == "Moderate" else "badge-low")
        st.markdown(
            f'<span class="{badge_cls}">Reliability: {lvl}</span> &nbsp; <small>{rel["explanation"]}</small>',
            unsafe_allow_html=True,
        )

        # Conformal interval visual chart
        fig_int = go.Figure()
        fig_int.add_trace(
            go.Scatter(
                x=[i90["lower"], i90["upper"]],
                y=["Valuation Range", "Valuation Range"],
                mode="lines",
                line={"color": "#93c5fd", "width": 16},
                name=f"90% Conformal (${i90['lower']:,.0f} – ${i90['upper']:,.0f})",
            )
        )
        fig_int.add_trace(
            go.Scatter(
                x=[i80["lower"], i80["upper"]],
                y=["Valuation Range", "Valuation Range"],
                mode="lines",
                line={"color": "#1d4ed8", "width": 16},
                name=f"80% Conformal (${i80['lower']:,.0f} – ${i80['upper']:,.0f})",
            )
        )
        fig_int.add_trace(
            go.Scatter(
                x=[usd_p],
                y=["Valuation Range"],
                mode="markers",
                marker={"color": "#dc2626", "size": 14, "symbol": "diamond"},
                name=f"Point Estimate (${usd_p:,.0f})",
            )
        )
        fig_int.update_layout(
            height=190,
            margin={"l": 10, "r": 10, "t": 30, "b": 25},
            xaxis_title="Price ($ USD)",
            legend={"orientation": "h", "y": 1.32},
        )
        st.plotly_chart(fig_int, use_container_width=True)

        factors = result.get("top_influencing_factors") or []
        if factors:
            st.markdown("#### Key Factors Influencing This Estimate (Local TreeSHAP)")
            fac_df = pd.DataFrame(factors).iloc[::-1]
            fac_df["label"] = fac_df.apply(lambda r: f"{r['feature']} = {r['feature_value']}", axis=1)
            fig_sh = px.bar(
                fac_df,
                x="approx_price_effect_pct",
                y="label",
                orientation="h",
                color=fac_df["approx_price_effect_pct"].apply(lambda v: "Positive" if v >= 0 else "Negative"),
                color_discrete_map={"Positive": "#16a34a", "Negative": "#dc2626"},
                labels={"approx_price_effect_pct": "Approx. Multiplicative Impact (%)", "label": "Feature"},
            )
            fig_sh.update_layout(height=280, margin={"l": 10, "r": 10, "t": 15, "b": 20}, showlegend=False)
            st.plotly_chart(fig_sh, use_container_width=True)


def render_market_explorer_page(eda: dict[str, Any]) -> None:
    st.header("Tashkent Residential Market Explorer")
    st.caption(
        "Aggregated market statistics derived exclusively from 1,995 validated Tashkent residential listings "
        "(privacy-preserving district & segment summaries; zero fabricated records or exposed raw listings)."
    )
    if not eda:
        st.warning("Market summary report (`data/reports/eda_summary.json`) was not found.")
        return

    dist_df = pd.DataFrame(eda["district_summary"])
    c1, c2 = st.columns(2)
    with c1:
        fig1 = px.bar(
            dist_df.sort_values("median_ppsqm_usd", ascending=True),
            x="median_ppsqm_usd",
            y="district",
            orientation="h",
            color="median_ppsqm_usd",
            color_continuous_scale="Blues",
            title="Median Price per m² ($ USD) by Tashkent District",
            labels={"median_ppsqm_usd": "Median $/m² (USD)", "district": "District"},
        )
        fig1.update_layout(coloraxis_showscale=False, height=430)
        st.plotly_chart(fig1, use_container_width=True)

    with c2:
        fig2 = px.bar(
            dist_df.sort_values("median_price_usd", ascending=True),
            x="median_price_usd",
            y="district",
            orientation="h",
            color="count",
            color_continuous_scale="Teal",
            title="Median Total Property Price ($ USD) & Listing Volume",
            labels={"median_price_usd": "Median Price ($ USD)", "district": "District", "count": "Listings"},
        )
        fig2.update_layout(height=430)
        st.plotly_chart(fig2, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        cond_df = pd.DataFrame(eda["condition_summary"])
        fig3 = px.bar(
            cond_df,
            x="condition",
            y="median_ppsqm_usd",
            color="condition",
            title="Median Price per m² by Renovation Condition",
            labels={"median_ppsqm_usd": "Median $/m² (USD)", "condition": "Condition"},
        )
        fig3.update_layout(showlegend=False, height=360)
        st.plotly_chart(fig3, use_container_width=True)

    with c4:
        bt_df = pd.DataFrame(eda["apartment_building_type_summary"])
        fig4 = px.bar(
            bt_df,
            x="building_type",
            y=["median_ppsqm_usd"],
            text_auto=True,
            title="Apartments: New Buildings vs Secondary Market (Median $/m²)",
            labels={"value": "Median $/m² (USD)", "building_type": "Building Type"},
        )
        fig4.update_layout(showlegend=False, height=360)
        st.plotly_chart(fig4, use_container_width=True)


def render_model_insights_page(
    ev: dict[str, Any],
    expl: dict[str, Any],
    unc: dict[str, Any],
) -> None:
    st.header("Model Performance, Explainability & Uncertainty Insights")
    if not ev:
        st.warning("Evaluation report (`final_test_evaluation.json`) is not yet available.")
        return

    tm = ev["test_metrics"]
    st.subheader(f"Selected Champion: {ev['champion_model']}")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Locked Test MAE", f"${tm['mae_usd']:,.0f}")
    k2.metric("Locked Test MedAE", f"${tm['medae_usd']:,.0f}")
    k3.metric("Locked Test MAPE / MdAPE", f"{tm['mape_pct']:.1f}% / {tm['mdape_pct']:.1f}%")
    k4.metric("Within ±15% / ±20%", f"{tm['within_15pct']:.1f}% / {tm['within_20pct']:.1f}%")

    # Champion vs Baselines on Locked Test
    comp_rows = [{"Model": ev["champion_model"], **tm}] + [
        {"Model": b["model_name"], **b["test_metrics"]} for b in ev["baseline_test_comparison"]
    ]
    st.markdown("#### Locked Test Comparison Against Baselines (`n = 301` Unseen Listings)")
    st.dataframe(
        pd.DataFrame(comp_rows)[
            ["Model", "mae_usd", "medae_usd", "rmse_usd", "r2", "mape_pct", "mdape_pct", "within_15pct", "within_20pct"]
        ],
        use_container_width=True,
        hide_index=True,
    )

    col1, col2 = st.columns(2)
    if expl and expl.get("permutation_importance_primary_features"):
        with col1:
            p_df = pd.DataFrame(expl["permutation_importance_primary_features"]).sort_values("mae_increase_usd")
            fig_p = px.bar(
                p_df,
                x="mae_increase_usd",
                y="feature",
                orientation="h",
                title="Primary Input Permutation Importance (Val MAE Increase $)",
                labels={"mae_increase_usd": "MAE Increase ($ USD)", "feature": "Input Feature"},
            )
            st.plotly_chart(fig_p, use_container_width=True)

    if expl and expl.get("global_shap_top15"):
        with col2:
            s_df = pd.DataFrame(expl["global_shap_top15"][:12]).iloc[::-1]
            fig_s = px.bar(
                s_df,
                x="mean_abs_shap_log",
                y="engineered_feature",
                orientation="h",
                title="Global TreeSHAP Ranking (Top 12 Engineered Features)",
                labels={"mean_abs_shap_log": "Mean |SHAP| (log USD)", "engineered_feature": "Engineered Feature"},
            )
            st.plotly_chart(fig_s, use_container_width=True)

    if unc:
        st.markdown("#### Conformal Prediction Interval Calibration on Locked Test Set")
        u1, u2 = st.columns(2)
        u1.info(
            f"**80% Nominal Interval** → Empirical Test Coverage: **{unc['test_marginal_coverage_80_pct']}%** "
            f"(Median Width: ${unc['median_width_80_usd']:,.0f})"
        )
        u2.info(
            f"**90% Nominal Interval** → Empirical Test Coverage: **{unc['test_marginal_coverage_90_pct']}%** "
            f"(Median Width: ${unc['median_width_90_usd']:,.0f})"
        )

    st.markdown("#### Documented Model Limitations")
    st.markdown(
        "- **Asking vs Closing Prices**: Trained on public residential listing asking prices; negotiated closing prices in Tashkent typically differ by 3–8%.\n"
        "- **Detached Houses & Land Acreage (`сотки`)**: Detached houses (`>150 m²`) exhibit wider variance because land plot size is not captured in apartment-centric schemas.\n"
        "- **Peripheral District Density**: `Yangihayot`, `Olmazor`, and `Uchtepa` have fewer than 40 listings each, triggering conservative reliability notices."
    )


def render_about_page() -> None:
    st.header("About This Project")
    st.markdown(
        """
        ### Mission & Business Motivation
        Residential property buyers, sellers, and analysts in Tashkent face fragmented listing portals,
        mixed USD/UZS pricing conventions, and wide asking-price dispersion across administrative districts.
        **Tashkent Real Estate Price Predictor** provides a transparent, reproducible ML estimation tool
        that pairs point valuations with calibrated conformal intervals and local TreeSHAP explanations.

        ### Legal Data Governance & Attribution
        - **Source Audit**: Prior to writing collection code, `robots.txt` and verbatim Terms of Service were
          audited across 9 Uzbek property platforms (`docs/DATA_SOURCE_RESEARCH.md`). Platforms prohibiting
          automated access (`OLX.uz`, `Uybor.uz`, `Joymee.uz`, `Urbo.uz`, `Domtut.uz`) were strictly excluded.
        - **Approved Sources**: Collected politely with rate limiting (`>= 1.0–1.15s`), resumable checkpoints,
          and mandatory hyperlink attribution from [Realt24.uz](https://realt24.uz/) and
          [Tashkent Etagi](https://tashkent.etagi.com/), normalized with official
          [Central Bank of Uzbekistan](https://cbu.uz/) USD/UZS reference rates.
        - **Zero PII Storage**: Seller phone numbers and account identifiers are scrubbed in memory before
          any data touches disk.

        ### Technology Stack
        - **Data & ML**: Python 3.12, Pandas, PyArrow, Scikit-learn, CatBoost, XGBoost, Optuna, SHAP
        - **Backend**: FastAPI, Pydantic v2, Uvicorn
        - **Frontend**: Streamlit, Plotly, HTTPX
        - **Quality Assurance**: Pytest, Ruff, MyPy
        """
    )


def main() -> None:
    st.set_page_config(
        page_title="Tashkent Real Estate Price Predictor",
        page_icon="🏙️",
        layout="wide",
    )
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    client = RealEstateAPIClient(base_url=os.getenv("BACKEND_API_URL", "http://127.0.0.1:8000"))
    health = client.get_health()
    eda = load_json_report("eda_summary.json")
    ev = load_json_report("final_test_evaluation.json")
    expl = load_json_report("explainability_summary.json")
    unc = load_json_report("uncertainty_summary.json")

    pages = [
        "Home",
        "Price Predictor",
        "Market Explorer",
        "Model Insights",
        "About",
    ]
    qp_page = st.query_params.get("page", "")
    default_idx = pages.index(qp_page) if qp_page in pages else 0

    with st.sidebar:
        st.title("🏙️ Tashkent RE Valuation")
        page = st.radio(
            "Navigation",
            options=pages,
            index=default_idx,
        )
        st.divider()
        if health.get("model_available"):
            st.success(f"API Connected • v{health.get('model_version')}")
        else:
            st.warning("API Offline • Start FastAPI on :8000")
        st.caption("Sources: Realt24.uz & Tashkent Etagi • FX: CBU.uz")

    if page == "Home":
        render_home_page(client, eda, health)
    elif page == "Price Predictor":
        render_predictor_page(client, eda)
    elif page == "Market Explorer":
        render_market_explorer_page(eda)
    elif page == "Model Insights":
        render_model_insights_page(ev, expl, unc)
    elif page == "About":
        render_about_page()


if __name__ == "__main__":
    main()
