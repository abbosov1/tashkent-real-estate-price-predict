"""Multilingual (UZ / RU / EN) PropTech Web Application: Tashkent Real Estate Price Predictor."""

from __future__ import annotations

import os
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from frontend.streamlit_app.api_client import BackendClientError, RealEstateAPIClient
from frontend.streamlit_app.data_views import load_json_report, load_spatial_listings
from frontend.streamlit_app.i18n import (
    BUILDING_TYPE_LABELS,
    CONDITION_LABELS,
    DISTRICT_COORDS,
    DISTRICT_LABELS,
    FEATURE_LABELS,
    LANG_DISPLAY,
    PROPERTY_TYPE_LABELS,
    RELIABILITY_LABELS,
    SUPPORTED_LANGS,
    format_factor_label,
    label_for,
    tr,
)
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


def _init_predictor_state() -> None:
    defaults: dict[str, Any] = {
        "p_district": "Chilonzor",
        "p_prop_type": "Apartment",
        "p_bldg_type": "New building",
        "p_condition": "Euro / Modern",
        "p_area": 75.0,
        "p_rooms": 3,
        "p_floor": 4,
        "p_total_floors": 9,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _apply_preset(
    district: str,
    bldg: str,
    cond: str,
    area: float,
    rooms: int,
    floor: int,
    tfloors: int,
) -> None:
    st.session_state["p_district"] = district
    st.session_state["p_prop_type"] = "Apartment"
    st.session_state["p_bldg_type"] = bldg
    st.session_state["p_condition"] = cond
    st.session_state["p_area"] = area
    st.session_state["p_rooms"] = rooms
    st.session_state["p_floor"] = floor
    st.session_state["p_total_floors"] = tfloors


def render_home_page(
    client: RealEstateAPIClient,
    eda: dict[str, Any],
    health: dict[str, Any],
    lang: str,
) -> None:
    st.markdown(
        f"""
        <div class="hero-card">
            <div class="hero-pill">{tr(lang, 'hero_badge')}</div>
            <h1>{tr(lang, 'hero_title')}</h1>
            <p>{tr(lang, 'hero_sub')}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    total_rec = eda.get("total_records", 3133)
    unique_grp = eda.get("unique_property_groups", 2632)
    med_price = eda.get("median_price_usd", 95000)
    med_ppsqm = eda.get("median_price_per_sqm_usd", 1474)

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(
        f'<div class="kpi-box"><div class="kpi-label">{tr(lang, "kpi_listings")}</div>'
        f'<div class="kpi-value">{total_rec:,}</div>'
        f'<div class="kpi-sub">{unique_grp:,} {tr(lang, "kpi_clusters")}</div></div>',
        unsafe_allow_html=True,
    )
    c2.markdown(
        f'<div class="kpi-box"><div class="kpi-label">{tr(lang, "kpi_districts")}</div>'
        f'<div class="kpi-value">12 / 12</div>'
        f'<div class="kpi-sub">{tr(lang, "kpi_districts_sub")}</div></div>',
        unsafe_allow_html=True,
    )
    c3.markdown(
        f'<div class="kpi-box"><div class="kpi-label">{tr(lang, "kpi_median")}</div>'
        f'<div class="kpi-value">${med_price:,.0f}</div>'
        f'<div class="kpi-sub">{tr(lang, "kpi_median_sub")}: ${med_ppsqm:,.0f} / m²</div></div>',
        unsafe_allow_html=True,
    )
    api_label = "Online" if health.get("model_available") else "Offline"
    ver_label = f"CatBoost v{health.get('model_version')}" if health.get("model_version") else "FastAPI :8000"
    c4.markdown(
        f'<div class="kpi-box"><div class="kpi-label">{tr(lang, "kpi_api")}</div>'
        f'<div class="kpi-value">{api_label}</div>'
        f'<div class="kpi-sub">{ver_label}</div></div>',
        unsafe_allow_html=True,
    )

    st.markdown(f"### {tr(lang, 'how_title')}")
    col_a, col_b, col_c = st.columns(3)
    col_a.markdown(
        f'<div class="feature-step"><h4>{tr(lang, "how_1_t")}</h4><p>{tr(lang, "how_1_b")}</p></div>',
        unsafe_allow_html=True,
    )
    col_b.markdown(
        f'<div class="feature-step"><h4>{tr(lang, "how_2_t")}</h4><p>{tr(lang, "how_2_b")}</p></div>',
        unsafe_allow_html=True,
    )
    col_c.markdown(
        f'<div class="feature-step"><h4>{tr(lang, "how_3_t")}</h4><p>{tr(lang, "how_3_b")}</p></div>',
        unsafe_allow_html=True,
    )

    st.markdown(f"### {tr(lang, 'dist_table_title')}")
    if eda.get("district_summary"):
        dist_df = pd.DataFrame(eda["district_summary"]).copy()
        dist_df["district_localized"] = dist_df["district"].apply(
            lambda d: label_for(DISTRICT_LABELS, str(d), lang)
        )
        st.dataframe(
            dist_df[
                ["district_localized", "count", "median_price_usd", "median_ppsqm_usd", "median_area_sqm"]
            ].rename(
                columns={
                    "district_localized": label_for(FEATURE_LABELS, "district", lang),
                    "count": "Listings",
                    "median_price_usd": "Median ($ USD)",
                    "median_ppsqm_usd": "Median $/m²",
                    "median_area_sqm": "Median Area (m²)",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

    if health.get("model_available"):
        try:
            info = client.get_model_info()
            with st.expander(tr(lang, "model_spec_expander"), expanded=False):
                st.json(
                    {
                        "model_name": info["model_name"],
                        "model_version": info["model_version"],
                        "dataset_version": info["dataset_version"],
                        "train_rows": info["evaluation_metadata"]["train_rows"],
                        "exchange_rate": info["exchange_rate"],
                        "locked_test_metrics": info["evaluation_metadata"]["test_metrics"],
                    }
                )
        except BackendClientError:
            pass


def render_predictor_page(
    client: RealEstateAPIClient,
    eda: dict[str, Any],
    lang: str,
) -> None:
    _init_predictor_state()
    st.header(tr(lang, "pred_title"))
    st.caption(tr(lang, "pred_caption"))

    # Quick scenario preset bar
    p_lbl, p_b1, p_b2, p_b3 = st.columns([0.9, 1.3, 1.3, 1.3])
    p_lbl.markdown(f"**{tr(lang, 'preset_label')}**")
    if p_b1.button(tr(lang, "preset_1"), key="preset_chil", use_container_width=True):
        _apply_preset("Chilonzor", "New building", "Euro / Modern", 75.0, 3, 4, 9)
    if p_b2.button(tr(lang, "preset_2"), key="preset_mira", use_container_width=True):
        _apply_preset("Mirabad", "New building", "Euro / Modern", 125.0, 4, 7, 12)
    if p_b3.button(tr(lang, "preset_3"), key="preset_serg", use_container_width=True):
        _apply_preset("Sergeli", "Secondary", "Cosmetic / Good", 56.0, 2, 3, 9)

    try:
        districts = client.get_districts()
    except BackendClientError:
        districts = list(TASHKENT_DISTRICTS)

    prop_options = ["Apartment", "House", "Townhouse"]
    bldg_options = ["New building", "Secondary", "Unknown"]
    cond_options = [
        "Euro / Modern",
        "Cosmetic / Good",
        "Shell / Rough finish",
        "Needs renovation",
        "Unknown",
    ]

    left, right = st.columns([1.02, 1.28], gap="large")

    with left:
        with st.form("property_prediction_form"):
            st.subheader(tr(lang, "form_header"))
            f1, f2 = st.columns(2)
            with f1:
                cur_dist = st.session_state["p_district"]
                district = st.selectbox(
                    tr(lang, "lbl_district"),
                    options=districts,
                    index=districts.index(cur_dist) if cur_dist in districts else 0,
                    format_func=lambda d: label_for(DISTRICT_LABELS, d, lang),
                )
                st.caption(tr(lang, "property_type_scope"))
                property_type = st.selectbox(
                    tr(lang, "lbl_prop_type"),
                    options=prop_options,
                    index=prop_options.index(st.session_state["p_prop_type"]),
                    format_func=lambda p: label_for(PROPERTY_TYPE_LABELS, p, lang),
                )
                building_type = st.selectbox(
                    tr(lang, "lbl_bldg_type"),
                    options=bldg_options,
                    index=bldg_options.index(st.session_state["p_bldg_type"]),
                    format_func=lambda b: label_for(BUILDING_TYPE_LABELS, b, lang),
                )
                condition = st.selectbox(
                    tr(lang, "lbl_condition"),
                    options=cond_options,
                    index=cond_options.index(st.session_state["p_condition"]),
                    format_func=lambda c: label_for(CONDITION_LABELS, c, lang),
                )
            with f2:
                area = st.number_input(
                    tr(lang, "lbl_area"),
                    min_value=10.0,
                    max_value=1500.0,
                    value=float(st.session_state["p_area"]),
                    step=1.0,
                )
                rooms = st.number_input(
                    tr(lang, "lbl_rooms"),
                    min_value=1,
                    max_value=15,
                    value=int(st.session_state["p_rooms"]),
                    step=1,
                )
                floor = st.number_input(
                    tr(lang, "lbl_floor"),
                    min_value=1,
                    max_value=55,
                    value=int(st.session_state["p_floor"]),
                    step=1,
                )
                total_floors = st.number_input(
                    tr(lang, "lbl_total_floors"),
                    min_value=1,
                    max_value=55,
                    value=int(st.session_state["p_total_floors"]),
                    step=1,
                )

            def_lat, def_lon = DISTRICT_COORDS.get(district, (41.3111, 69.2797))
            use_coords = st.checkbox(tr(lang, "lbl_use_coords"), value=False)
            lat_col, lon_col = st.columns(2)
            with lat_col:
                lat_val = st.number_input(
                    tr(lang, "lbl_lat"),
                    min_value=41.15,
                    max_value=41.45,
                    value=float(def_lat),
                    step=0.001,
                    format="%.5f",
                    disabled=not use_coords,
                )
            with lon_col:
                lon_val = st.number_input(
                    tr(lang, "lbl_lon"),
                    min_value=69.10,
                    max_value=69.48,
                    value=float(def_lon),
                    step=0.001,
                    format="%.5f",
                    disabled=not use_coords,
                )

            submitted = st.form_submit_button(
                tr(lang, "btn_predict"),
                key="submit_valuation",
                type="primary",
                use_container_width=True,
            )

        # Sync form state on submit so preset & pin map stay aligned
        if submitted:
            st.session_state["p_district"] = district
            st.session_state["p_prop_type"] = property_type
            st.session_state["p_bldg_type"] = building_type
            st.session_state["p_condition"] = condition
            st.session_state["p_area"] = float(area)
            st.session_state["p_rooms"] = int(rooms)
            st.session_state["p_floor"] = int(floor)
            st.session_state["p_total_floors"] = int(total_floors)

        # Show interactive location pin map on left column below form (explicit center + plain Python lists)
        pin_lat = float(lat_val) if use_coords else float(DISTRICT_COORDS.get(district, (41.3111, 69.2797))[0])
        pin_lon = float(lon_val) if use_coords else float(DISTRICT_COORDS.get(district, (41.3111, 69.2797))[1])
        pin_label = label_for(DISTRICT_LABELS, district, lang)

        ref_lats: list[float] = []
        ref_lons: list[float] = []
        ref_texts: list[str] = []
        dist_summary_map = {str(r["district"]): r for r in eda.get("district_summary", [])}
        for d_name, (d_lat, d_lon) in DISTRICT_COORDS.items():
            if d_name == district and not use_coords:
                continue
            ref_lats.append(float(d_lat))
            ref_lons.append(float(d_lon))
            d_loc = label_for(DISTRICT_LABELS, d_name, lang)
            d_pps = dist_summary_map.get(d_name, {}).get("median_ppsqm_usd")
            ref_texts.append(f"{d_loc} (${d_pps:,.0f}/m²)" if d_pps else d_loc)

        fig_pin = go.Figure()
        if ref_lats:
            fig_pin.add_trace(
                go.Scattermap(
                    lat=ref_lats,
                    lon=ref_lons,
                    mode="markers",
                    marker={"size": 10, "color": "#0284c7", "opacity": 0.65},
                    text=ref_texts,
                    hovertemplate="<b>%{text}</b><extra></extra>",
                    showlegend=False,
                )
            )
        fig_pin.add_trace(
            go.Scattermap(
                lat=[pin_lat],
                lon=[pin_lon],
                mode="markers",
                marker={"size": 34, "color": "#ef4444", "opacity": 0.28},
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig_pin.add_trace(
            go.Scattermap(
                lat=[pin_lat],
                lon=[pin_lon],
                mode="markers+text",
                marker={"size": 15, "color": "#dc2626"},
                text=[pin_label],
                textposition="top center",
                textfont={"size": 12, "color": "#111827"},
                hovertemplate=(
                    f"<b>{pin_label}</b><br>Lat: {pin_lat:.5f}°N<br>Lon: {pin_lon:.5f}°E<extra></extra>"
                ),
                showlegend=False,
            )
        )
        fig_pin.update_layout(
            map={
                "style": "carto-voyager",
                "center": {"lat": pin_lat, "lon": pin_lon},
                "zoom": 11.8,
            },
            height=285,
            margin={"l": 0, "r": 0, "t": 30, "b": 0},
            title={"text": tr(lang, "map_pin_title"), "font": {"size": 13}},
        )
        st.plotly_chart(fig_pin, use_container_width=True)

    with right:
        st.subheader(tr(lang, "out_header"))
        if not submitted:
            st.info(tr(lang, "out_placeholder"))
            return

        if property_type != "Apartment":
            st.warning(tr(lang, "property_type_abstention"))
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

        with st.spinner(tr(lang, "spinner_text")):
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

        dist_med_ppsqm = None
        for d_row in eda.get("district_summary", []):
            if d_row["district"] == district:
                dist_med_ppsqm = float(d_row["median_ppsqm_usd"])
                break

        m1, m2, m3 = st.columns(3)
        m1.metric("Estimated Price (USD)", f"${usd_p:,.0f}", f"${pps_usd:,.0f} / m²", delta_color="off")
        uzs_short = f"{uzs_p / 1e9:.3f}B UZS" if uzs_p >= 1e9 else f"{uzs_p / 1e6:.1f}M UZS"
        m2.metric("Estimated Price (UZS)", uzs_short, f"{pps_uzs / 1e6:.2f}M / m²", delta_color="off")
        if dist_med_ppsqm:
            diff_pct = ((pps_usd - dist_med_ppsqm) / dist_med_ppsqm) * 100.0
            m3.metric(
                tr(lang, "metric_bench"),
                f"${dist_med_ppsqm:,.0f} / m²",
                f"{diff_pct:+.1f}% vs median",
                delta_color="normal",
            )

        st.caption(
            f"UZS: {uzs_p:,.0f} so'm | {fx['source']}: 1 USD = {fx['usd_to_uzs']:,.2f} UZS ({fx['official_date']}) "
            f"| {result['model_name']} v{result['model_version']}"
        )

        lvl = rel["reliability_level"]
        lvl_loc = label_for(RELIABILITY_LABELS, lvl, lang)
        badge_cls = "badge-high" if lvl == "High" else ("badge-moderate" if lvl == "Moderate" else "badge-low")
        st.markdown(
            f'<div class="val-banner"><span class="{badge_cls}">{lvl_loc}</span> '
            f'<div class="val-banner-note">'
            f'{tr(lang, "disclaimer_note")} (Train district listings: <b>{rel["district_training_count"]}</b>)</div></div>',
            unsafe_allow_html=True,
        )

        # Conformal interval chart
        st.markdown(f"##### {tr(lang, 'range_title')}")
        fig_int = go.Figure()
        fig_int.add_trace(
            go.Scatter(
                x=[i90["lower"], i90["upper"]],
                y=["Range", "Range"],
                mode="lines",
                line={"color": "#99f6e4", "width": 18},
                name=f"90% (${i90['lower']:,.0f} – ${i90['upper']:,.0f})",
            )
        )
        fig_int.add_trace(
            go.Scatter(
                x=[i80["lower"], i80["upper"]],
                y=["Range", "Range"],
                mode="lines",
                line={"color": "#0f766e", "width": 18},
                name=f"80% (${i80['lower']:,.0f} – ${i80['upper']:,.0f})",
            )
        )
        fig_int.add_trace(
            go.Scatter(
                x=[usd_p],
                y=["Range"],
                mode="markers",
                marker={"color": "#dc2626", "size": 15, "symbol": "diamond"},
                name=f"Estimate (${usd_p:,.0f})",
            )
        )
        fig_int.update_layout(
            height=175,
            margin={"l": 10, "r": 10, "t": 25, "b": 20},
            xaxis_title="USD ($)",
            yaxis_visible=False,
            legend={"orientation": "h", "y": 1.35},
        )
        st.plotly_chart(fig_int, use_container_width=True)

        factors = result.get("top_influencing_factors") or []
        if factors:
            st.markdown(f"##### {tr(lang, 'shap_title')}")
            fac_df = pd.DataFrame(factors).iloc[::-1].copy()
            fac_df["label"] = fac_df.apply(
                lambda r: format_factor_label(str(r["feature"]), r["feature_value"], lang),
                axis=1,
            )
            fig_sh = px.bar(
                fac_df,
                x="approx_price_effect_pct",
                y="label",
                orientation="h",
                color=fac_df["approx_price_effect_pct"].apply(lambda v: "Up" if v >= 0 else "Down"),
                color_discrete_map={"Up": "#0f766e", "Down": "#dc2626"},
                labels={"approx_price_effect_pct": "Impact (%)", "label": ""},
            )
            fig_sh.update_layout(height=275, margin={"l": 10, "r": 10, "t": 10, "b": 20}, showlegend=False)
            st.plotly_chart(fig_sh, use_container_width=True)


def render_market_explorer_page(eda: dict[str, Any], lang: str) -> None:
    st.header(tr(lang, "exp_title"))
    st.caption(tr(lang, "exp_caption"))
    if not eda:
        st.warning("Market summary report (`data/reports/eda_summary.json`) was not found.")
        return

    dist_df = pd.DataFrame(eda["district_summary"]).copy()
    dist_df["district_loc"] = dist_df["district"].apply(lambda d: label_for(DISTRICT_LABELS, str(d), lang))
    dist_df["lat"] = dist_df["district"].apply(lambda d: float(DISTRICT_COORDS.get(str(d), (41.31, 69.28))[0]))
    dist_df["lon"] = dist_df["district"].apply(lambda d: float(DISTRICT_COORDS.get(str(d), (41.31, 69.28))[1]))

    spatial_df = load_spatial_listings()
    tb1, tb2 = st.columns([2.2, 1.2])
    mode_options = ["districts", "points"] if not spatial_df.empty else ["districts"]
    with tb1:
        map_mode = st.radio(
            tr(lang, "map_mode_label"),
            options=mode_options,
            format_func=lambda m: (
                tr(lang, "map_mode_districts")
                if m == "districts"
                else f"{tr(lang, 'map_mode_points')} ({len(spatial_df):,})"
            ),
            horizontal=True,
            key="market_map_mode",
        )
    with tb2:
        style_map = {
            "Carto Voyager (HD)": "carto-voyager",
            "OpenStreetMap": "open-street-map",
            "Carto Dark": "carto-darkmatter",
        }
        style_choice = st.selectbox(
            tr(lang, "map_style_label"),
            options=list(style_map.keys()),
            index=0,
            key="market_map_style",
        )
    chosen_style = style_map[style_choice]
    text_color = "#f8fafc" if chosen_style == "carto-darkmatter" else "#0f172a"

    fig_map = go.Figure()
    if map_mode == "points" and not spatial_df.empty:
        pts = spatial_df.copy()
        pts["dist_loc"] = pts["district"].apply(lambda d: label_for(DISTRICT_LABELS, str(d), lang))
        pts["btype_loc"] = pts["building_type"].apply(lambda b: label_for(BUILDING_TYPE_LABELS, str(b), lang))
        hover_texts = [
            (
                f"<b>{d}</b> ({bt})<br>"
                f"Price: <b>${p:,.0f}</b> (${pps:,.0f}/m²)<br>"
                f"Area: {a:.0f} m² • Rooms: {int(rm) if pd.notna(rm) else '—'}"
            )
            for d, bt, p, pps, a, rm in zip(
                pts["dist_loc"],
                pts["btype_loc"],
                pts["price_usd"],
                pts["ppsqm_usd"],
                pts["area"],
                pts["rooms"],
                strict=False,
            )
        ]
        fig_map.add_trace(
            go.Scattermap(
                lat=[float(x) for x in pts["latitude"].tolist()],
                lon=[float(x) for x in pts["longitude"].tolist()],
                mode="markers",
                marker={
                    "size": 7.5,
                    "opacity": 0.80,
                    "color": [float(x) for x in pts["ppsqm_usd"].tolist()],
                    "colorscale": "Turbo",
                    "cmin": 800,
                    "cmax": 2600,
                    "showscale": True,
                    "colorbar": {"title": "$/m²"},
                },
                text=hover_texts,
                hovertemplate="%{text}<extra></extra>",
                showlegend=False,
            )
        )
    else:
        max_cnt = max(float(dist_df["count"].max()), 1.0)
        bubble_sizes = [float(20.0 + 24.0 * ((float(c) / max_cnt) ** 0.5)) for c in dist_df["count"].tolist()]
        labels = [
            f"{d} (${pps:,.0f}/m²)"
            for d, pps in zip(dist_df["district_loc"].tolist(), dist_df["median_ppsqm_usd"].tolist(), strict=False)
        ]
        hovers = [
            (
                f"<b>{d}</b><br>"
                f"Median $/m²: <b>${pps:,.0f}</b><br>"
                f"Median Price: <b>${mp:,.0f}</b><br>"
                f"Listings: <b>{int(cnt):,}</b>"
            )
            for d, pps, mp, cnt in zip(
                dist_df["district_loc"].tolist(),
                dist_df["median_ppsqm_usd"].tolist(),
                dist_df["median_price_usd"].tolist(),
                dist_df["count"].tolist(),
                strict=False,
            )
        ]
        fig_map.add_trace(
            go.Scattermap(
                lat=[float(x) for x in dist_df["lat"].tolist()],
                lon=[float(x) for x in dist_df["lon"].tolist()],
                mode="markers+text",
                marker={
                    "size": bubble_sizes,
                    "opacity": 0.88,
                    "color": [float(x) for x in dist_df["median_ppsqm_usd"].tolist()],
                    "colorscale": "Viridis",
                    "showscale": True,
                    "colorbar": {"title": "$/m²"},
                },
                text=labels,
                textposition="top center",
                textfont={"size": 11, "color": text_color},
                customdata=hovers,
                hovertemplate="%{customdata}<extra></extra>",
                showlegend=False,
            )
        )

    fig_map.update_layout(
        map={
            "style": chosen_style,
            "center": {"lat": 41.2840, "lon": 69.2720},
            "zoom": 10.15,
        },
        height=520,
        margin={"l": 0, "r": 0, "t": 40, "b": 0},
        title={"text": tr(lang, "exp_map_title"), "font": {"size": 15}},
    )
    st.plotly_chart(fig_map, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        fig1 = px.bar(
            dist_df.sort_values("median_ppsqm_usd", ascending=True),
            x="median_ppsqm_usd",
            y="district_loc",
            orientation="h",
            color="median_ppsqm_usd",
            color_continuous_scale="Teal",
            title="Median $/m² (USD)",
            labels={"median_ppsqm_usd": "$/m² (USD)", "district_loc": ""},
        )
        fig1.update_layout(coloraxis_showscale=False, height=420)
        st.plotly_chart(fig1, use_container_width=True)

    with c2:
        fig2 = px.bar(
            dist_df.sort_values("median_price_usd", ascending=True),
            x="median_price_usd",
            y="district_loc",
            orientation="h",
            color="count",
            color_continuous_scale="Blues",
            title="Median Total Price ($ USD) & Volume",
            labels={"median_price_usd": "Median ($ USD)", "district_loc": "", "count": "Listings"},
        )
        fig2.update_layout(height=420)
        st.plotly_chart(fig2, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        cond_df = pd.DataFrame(eda["condition_summary"]).copy()
        cond_df["cond_loc"] = cond_df["condition"].apply(lambda c: label_for(CONDITION_LABELS, str(c), lang))
        fig3 = px.bar(
            cond_df,
            x="cond_loc",
            y="median_ppsqm_usd",
            color="cond_loc",
            title=f"{label_for(FEATURE_LABELS, 'condition', lang)} — Median $/m²",
            labels={"median_ppsqm_usd": "$/m² (USD)", "cond_loc": ""},
        )
        fig3.update_layout(showlegend=False, height=350)
        st.plotly_chart(fig3, use_container_width=True)

    with c4:
        bt_df = pd.DataFrame(eda["apartment_building_type_summary"]).copy()
        bt_df["bt_loc"] = bt_df["building_type"].apply(lambda b: label_for(BUILDING_TYPE_LABELS, str(b), lang))
        fig4 = px.bar(
            bt_df,
            x="bt_loc",
            y="median_ppsqm_usd",
            text_auto=True,
            color="bt_loc",
            title=f"{label_for(FEATURE_LABELS, 'building_type', lang)} — Median $/m²",
            labels={"median_ppsqm_usd": "$/m² (USD)", "bt_loc": ""},
        )
        fig4.update_layout(showlegend=False, height=350)
        st.plotly_chart(fig4, use_container_width=True)


def render_model_insights_page(
    ev: dict[str, Any],
    expl: dict[str, Any],
    unc: dict[str, Any],
    lang: str,
) -> None:
    st.header(tr(lang, "ins_title"))
    if not ev:
        st.warning("Evaluation report (`final_test_evaluation.json`) is not yet available.")
        return

    tm = ev["test_metrics"]
    st.subheader(f"Champion: {ev['champion_model']}")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Locked Test MAE", f"${tm['mae_usd']:,.0f}")
    k2.metric("Locked Test MedAE", f"${tm['medae_usd']:,.0f}")
    k3.metric("Test MAPE / MdAPE", f"{tm['mape_pct']:.1f}% / {tm['mdape_pct']:.1f}%")
    k4.metric("Within ±15% / ±20%", f"{tm['within_15pct']:.1f}% / {tm['within_20pct']:.1f}%")

    comp_rows = [{"Model": ev["champion_model"], **tm}] + [
        {"Model": b["model_name"], **b["test_metrics"]} for b in ev["baseline_test_comparison"]
    ]
    st.markdown(f"#### {tr(lang, 'ins_comp_title')}")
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
            p_df["feat_loc"] = p_df["feature"].apply(lambda f: label_for(FEATURE_LABELS, str(f), lang))
            fig_p = px.bar(
                p_df,
                x="mae_increase_usd",
                y="feat_loc",
                orientation="h",
                title="Permutation Importance (Val MAE Increase $)",
                labels={"mae_increase_usd": "+MAE ($ USD)", "feat_loc": ""},
            )
            st.plotly_chart(fig_p, use_container_width=True)

    if expl and expl.get("global_shap_top15"):
        with col2:
            s_df = pd.DataFrame(expl["global_shap_top15"][:12]).iloc[::-1].copy()
            s_df["feat_loc"] = s_df["engineered_feature"].apply(lambda f: label_for(FEATURE_LABELS, str(f), lang))
            fig_s = px.bar(
                s_df,
                x="mean_abs_shap_log",
                y="feat_loc",
                orientation="h",
                title="Global TreeSHAP (Top 12 Features)",
                labels={"mean_abs_shap_log": "Mean |SHAP| (log USD)", "feat_loc": ""},
            )
            st.plotly_chart(fig_s, use_container_width=True)

    if unc:
        u1, u2 = st.columns(2)
        u1.info(
            f"**80% Interval** → Test Coverage: **{unc['test_marginal_coverage_80_pct']}%** "
            f"(Median Width: ${unc['median_width_80_usd']:,.0f})"
        )
        u2.info(
            f"**90% Interval** → Test Coverage: **{unc['test_marginal_coverage_90_pct']}%** "
            f"(Median Width: ${unc['median_width_90_usd']:,.0f})"
        )

    st.markdown(f"#### {tr(lang, 'ins_lim_title')}")
    st.markdown(tr(lang, "ins_lim_body"))


def render_about_page(lang: str) -> None:
    st.header(tr(lang, "about_title"))
    st.markdown(tr(lang, "about_body"))


def main() -> None:
    st.set_page_config(
        page_title="Tashkent Real Estate Price Predictor",
        page_icon="🏙️",
        layout="wide",
    )
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    qp_lang = st.query_params.get("lang", "uz")
    default_lang_idx = list(SUPPORTED_LANGS).index(qp_lang) if qp_lang in SUPPORTED_LANGS else 0

    client = RealEstateAPIClient(base_url=os.getenv("BACKEND_API_URL", "http://127.0.0.1:8000"))
    health = client.get_health()
    eda = load_json_report("eda_summary.json")
    ev = load_json_report("final_test_evaluation.json")
    expl = load_json_report("explainability_summary.json")
    unc = load_json_report("uncertainty_summary.json")

    canonical_pages = ["Home", "Price Predictor", "Market Explorer", "Model Insights", "About"]
    page_key_map = {
        "Home": "nav_home",
        "Price Predictor": "nav_predictor",
        "Market Explorer": "nav_explorer",
        "Model Insights": "nav_insights",
        "About": "nav_about",
    }
    qp_page = st.query_params.get("page", "")
    default_page_idx = canonical_pages.index(qp_page) if qp_page in canonical_pages else 0

    with st.sidebar:
        st.markdown("### 🏙️ Tashkent PropTech AI")
        lang = st.selectbox(
            "Til / Язык / Language",
            options=list(SUPPORTED_LANGS),
            index=default_lang_idx,
            format_func=lambda code: LANG_DISPLAY.get(code, code),
            key="ui_lang",
        )
        page = st.radio(
            tr(lang, "nav_label"),
            options=canonical_pages,
            index=default_page_idx,
            format_func=lambda p: tr(lang, page_key_map[p]),
            key="ui_page",
        )
        st.divider()
        if health.get("model_available"):
            st.success(f"{tr(lang, 'api_online')} • v{health.get('model_version')}")
        else:
            st.warning(tr(lang, "api_offline"))
        st.caption("Sources: Realt24.uz & Tashkent Etagi • FX: CBU.uz")

    if page == "Home":
        render_home_page(client, eda, health, lang)
    elif page == "Price Predictor":
        render_predictor_page(client, eda, lang)
    elif page == "Market Explorer":
        render_market_explorer_page(eda, lang)
    elif page == "Model Insights":
        render_model_insights_page(ev, expl, unc, lang)
    elif page == "About":
        render_about_page(lang)


if __name__ == "__main__":
    main()
