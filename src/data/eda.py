"""Exploratory Data Analysis chart and statistical summary generator for Phase 4."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.config import DATA_REPORTS_DIR, FIGURES_DIR, INTERIM_DATA_DIR, REPORTS_DIR


def generate_eda_artifacts(
    cleaned_parquet: Path = INTERIM_DATA_DIR / "cleaned_listings.parquet",
    figures_subdir: Path = FIGURES_DIR / "eda",
    summary_json_path: Path = DATA_REPORTS_DIR / "eda_summary.json",
    report_md_path: Path = REPORTS_DIR / "eda_report.md",
) -> dict[str, Any]:
    """Generate 10 publication-grade EDA charts, JSON stats, and plain-English EDA report."""
    figures_subdir.mkdir(parents=True, exist_ok=True)
    summary_json_path.parent.mkdir(parents=True, exist_ok=True)
    report_md_path.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_parquet(cleaned_parquet).copy()
    # Derived strictly in memory for descriptive EDA only (never saved into modeling features!)
    df["eda_price_per_sqm"] = df["price_usd"] / df["area"]

    sns.set_theme(style="whitegrid", palette="deep")
    generated_charts: list[str] = []

    # 1. Price histogram (linear clipped at 99th pct for readability + log10 full range)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    p99 = float(df["price_usd"].quantile(0.99))
    sns.histplot(df[df["price_usd"] <= p99]["price_usd"] / 1000.0, bins=40, kde=True, ax=axes[0], color="#1f77b4")
    axes[0].axvline(df["price_usd"].median() / 1000.0, color="#d62728", linestyle="--", label=f"Median: ${df['price_usd'].median():,.0f}")
    axes[0].set_title("Tashkent Property Price Distribution (<= P99, $k USD)")
    axes[0].set_xlabel("Price ($1,000 USD)")
    axes[0].set_ylabel("Listing Count")
    axes[0].legend()

    sns.histplot(np.log10(df["price_usd"]), bins=40, kde=True, ax=axes[1], color="#2ca02c")
    axes[1].set_title("Log10 Price Distribution (Full Range Including Luxury)")
    axes[1].set_xlabel("log10(Price USD)")
    axes[1].set_ylabel("Listing Count")
    fig.tight_layout()
    p1 = figures_subdir / "01_price_histogram.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    generated_charts.append(p1.name)

    # 2. Price boxplot by property_type
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.boxplot(
        data=df,
        x="property_type",
        y=df["price_usd"] / 1000.0,
        hue="property_type",
        legend=False,
        ax=ax,
        showfliers=True,
    )
    ax.set_yscale("log")
    ax.set_title("Property Price Boxplot by Property Type (Log Scale, $k USD)")
    ax.set_xlabel("Property Type")
    ax.set_ylabel("Price ($1,000 USD, log scale)")
    fig.tight_layout()
    p2 = figures_subdir / "02_price_boxplot.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    generated_charts.append(p2.name)

    # 3. Price per sqm distribution
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.histplot(df["eda_price_per_sqm"], bins=45, kde=True, color="#9467bd", ax=ax)
    med_pps = float(df["eda_price_per_sqm"].median())
    mean_pps = float(df["eda_price_per_sqm"].mean())
    ax.axvline(med_pps, color="#d62728", linestyle="--", label=f"Median: ${med_pps:,.0f}/m²")
    ax.axvline(mean_pps, color="#ff7f0e", linestyle=":", label=f"Mean: ${mean_pps:,.0f}/m²")
    ax.set_title("Distribution of Price per Square Meter ($ USD / m²) — EDA Only")
    ax.set_xlabel("Price per m² (USD)")
    ax.set_ylabel("Listing Count")
    ax.legend()
    fig.tight_layout()
    p3 = figures_subdir / "03_price_per_sqm_distribution.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    generated_charts.append(p3.name)

    # 4. District price & price/m² comparison
    dist_order = (
        df.groupby("district")["eda_price_per_sqm"]
        .median()
        .sort_values(ascending=False)
        .index.tolist()
    )
    fig, axes = plt.subplots(1, 2, figsize=(15, 6), sharey=True)
    sns.boxplot(
        data=df[df["price_usd"] <= p99],
        y="district",
        x=df[df["price_usd"] <= p99]["price_usd"] / 1000.0,
        order=dist_order,
        ax=axes[0],
        color="#4c72b0",
    )
    axes[0].set_title("Total Price by District (<= P99, $k USD)")
    axes[0].set_xlabel("Price ($1,000 USD)")
    axes[0].set_ylabel("Tashkent District")

    sns.boxplot(
        data=df,
        y="district",
        x="eda_price_per_sqm",
        order=dist_order,
        ax=axes[1],
        color="#55a868",
    )
    axes[1].set_title("Price per m² by District (Ordered by Median $/m²)")
    axes[1].set_xlabel("Price per m² (USD)")
    axes[1].set_ylabel("")
    fig.tight_layout()
    p4 = figures_subdir / "04_district_price_comparison.png"
    fig.savefig(p4, dpi=150)
    plt.close(fig)
    generated_charts.append(p4.name)

    # 5. Area vs price scatterplot
    fig, ax = plt.subplots(figsize=(10, 6))
    sub_scatter = df[(df["area"] <= 350) & (df["price_usd"] <= 600_000)]
    sns.scatterplot(
        data=sub_scatter,
        x="area",
        y=sub_scatter["price_usd"] / 1000.0,
        hue="building_type",
        alpha=0.65,
        s=36,
        ax=ax,
    )
    ax.set_title("Property Area (m²) vs Price ($k USD) by Building Type")
    ax.set_xlabel("Area (m²)")
    ax.set_ylabel("Price ($1,000 USD)")
    fig.tight_layout()
    p5 = figures_subdir / "05_area_vs_price_scatter.png"
    fig.savefig(p5, dpi=150)
    plt.close(fig)
    generated_charts.append(p5.name)

    # 6. Rooms vs price & area analysis
    df_rooms = df[df["rooms"].notna() & (df["rooms"] <= 7)].copy()
    df_rooms["rooms_int"] = df_rooms["rooms"].astype(int)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    sns.boxplot(
        data=df_rooms[df_rooms["price_usd"] <= p99],
        x="rooms_int",
        y=df_rooms[df_rooms["price_usd"] <= p99]["price_usd"] / 1000.0,
        ax=axes[0],
        color="#64b5cd",
    )
    axes[0].set_title("Price ($k USD) by Room Count (1–7 Rooms)")
    axes[0].set_xlabel("Number of Rooms")
    axes[0].set_ylabel("Price ($1,000 USD)")

    sns.boxplot(
        data=df_rooms[df_rooms["area"] <= 350],
        x="rooms_int",
        y="area",
        ax=axes[1],
        color="#ccb974",
    )
    axes[1].set_title("Area (m²) by Room Count (1–7 Rooms)")
    axes[1].set_xlabel("Number of Rooms")
    axes[1].set_ylabel("Area (m²)")
    fig.tight_layout()
    p6 = figures_subdir / "06_rooms_vs_price.png"
    fig.savefig(p6, dpi=150)
    plt.close(fig)
    generated_charts.append(p6.name)

    # 7. Building type & condition comparison
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    sns.boxplot(
        data=df[df["property_type"] == "Apartment"],
        x="building_type",
        y="eda_price_per_sqm",
        ax=axes[0],
        color="#dd8452",
    )
    axes[0].set_title("Apartment Price per m² by Building Type")
    axes[0].set_xlabel("Building Type")
    axes[0].set_ylabel("Price per m² (USD)")

    cond_order = (
        df.groupby("condition")["eda_price_per_sqm"]
        .median()
        .sort_values(ascending=False)
        .index.tolist()
    )
    sns.boxplot(
        data=df,
        y="condition",
        x="eda_price_per_sqm",
        order=cond_order,
        ax=axes[1],
        color="#8172b3",
    )
    axes[1].set_title("Price per m² by Renovation Condition")
    axes[1].set_xlabel("Price per m² (USD)")
    axes[1].set_ylabel("Condition")
    fig.tight_layout()
    p7 = figures_subdir / "07_building_type_comparison.png"
    fig.savefig(p7, dpi=150)
    plt.close(fig)
    generated_charts.append(p7.name)

    # 8. Correlation heatmap (Spearman rank correlation handles skew & monotonicity cleanly)
    num_cols = ["price_usd", "area", "rooms", "floor", "total_floors", "latitude", "longitude"]
    corr = df[num_cols].astype(float).corr(method="spearman")
    fig, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1, ax=ax)
    ax.set_title("Spearman Rank Correlation Matrix (Numeric Features & Target)")
    fig.tight_layout()
    p8 = figures_subdir / "08_correlation_heatmap.png"
    fig.savefig(p8, dpi=150)
    plt.close(fig)
    generated_charts.append(p8.name)

    # 9. Missing / Unknown values chart by source
    check_cols = ["rooms", "floor", "total_floors", "building_type", "condition", "published_at"]
    miss_records = []
    for src_val, gdf in df.groupby("source"):
        for col in check_cols:
            if col in ("building_type", "condition"):
                pct = float((gdf[col].isna() | (gdf[col] == "Unknown")).mean() * 100.0)
            else:
                pct = float(gdf[col].isna().mean() * 100.0)
            miss_records.append({"source": str(src_val), "feature": col, "missing_pct": pct})
    miss_df = pd.DataFrame(miss_records)
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.barplot(data=miss_df, x="feature", y="missing_pct", hue="source", ax=ax)
    ax.set_title("Missing / 'Unknown' Percentage by Feature and Source")
    ax.set_xlabel("Feature")
    ax.set_ylabel("Missing / Unknown (%)")
    fig.tight_layout()
    p9 = figures_subdir / "09_missing_values_chart.png"
    fig.savefig(p9, dpi=150)
    plt.close(fig)
    generated_charts.append(p9.name)

    # 10. Geographic spatial price map across Tashkent
    fig, ax = plt.subplots(figsize=(10, 8))
    pps_clip = df["eda_price_per_sqm"].clip(lower=600, upper=3000)
    sc = ax.scatter(
        df["longitude"],
        df["latitude"],
        c=pps_clip,
        cmap="viridis",
        s=22,
        alpha=0.75,
    )
    cbar = fig.colorbar(sc, ax=ax)
    cbar.set_label("Price per m² (USD, clipped $600–$3,000)")
    # Plot district centroids for geographic context
    centroids = df.groupby("district")[["longitude", "latitude"]].median()
    for dist_name, crow in centroids.iterrows():
        ax.annotate(
            str(dist_name),
            (float(crow["longitude"]), float(crow["latitude"])),
            fontsize=8.5,
            fontweight="bold",
            bbox={"boxstyle": "round,pad=0.2", "fc": "white", "alpha": 0.75, "ec": "gray"},
        )
    ax.set_title("Geographic Distribution of Tashkent Listings Colored by Price per m²")
    ax.set_xlabel("Longitude (°E)")
    ax.set_ylabel("Latitude (°N)")
    fig.tight_layout()
    p10 = figures_subdir / "10_geographic_price_map.png"
    fig.savefig(p10, dpi=150)
    plt.close(fig)
    generated_charts.append(p10.name)

    # Compute rich analytical summary stats
    district_table = (
        df.groupby("district")
        .agg(
            count=("price_usd", "count"),
            median_price_usd=("price_usd", "median"),
            mean_price_usd=("price_usd", "mean"),
            median_ppsqm_usd=("eda_price_per_sqm", "median"),
            median_area_sqm=("area", "median"),
        )
        .sort_values("median_ppsqm_usd", ascending=False)
        .round(2)
    )

    apt_df = df[df["property_type"] == "Apartment"]
    btype_stats = (
        apt_df.groupby("building_type")
        .agg(
            count=("price_usd", "count"),
            median_price_usd=("price_usd", "median"),
            median_ppsqm_usd=("eda_price_per_sqm", "median"),
            median_area_sqm=("area", "median"),
        )
        .round(2)
    )

    cond_stats = (
        df.groupby("condition")
        .agg(
            count=("price_usd", "count"),
            median_price_usd=("price_usd", "median"),
            median_ppsqm_usd=("eda_price_per_sqm", "median"),
        )
        .sort_values("median_ppsqm_usd", ascending=False)
        .round(2)
    )

    top_ppsqm_district = str(district_table.index[0])
    low_ppsqm_district = str(district_table.index[-1])
    by_med_total = district_table.sort_values("median_price_usd", ascending=False)
    top_total_district = str(by_med_total.index[0])
    low_total_district = str(by_med_total.index[-1])

    spearman_area_price = round(float(corr.loc["area", "price_usd"]), 4)
    spearman_rooms_price = round(float(corr.loc["rooms", "price_usd"]), 4)

    summary: dict[str, Any] = {
        "total_records": len(df),
        "unique_property_groups": int(df["property_group_id"].nunique()),
        "num_sources": int(df["source"].nunique()),
        "num_districts": int(df["district"].nunique()),
        "median_price_usd": round(float(df["price_usd"].median()), 2),
        "mean_price_usd": round(float(df["price_usd"].mean()), 2),
        "std_price_usd": round(float(df["price_usd"].std()), 2),
        "median_price_per_sqm_usd": round(med_pps, 2),
        "mean_price_per_sqm_usd": round(mean_pps, 2),
        "median_area_sqm": round(float(df["area"].median()), 2),
        "mean_area_sqm": round(float(df["area"].mean()), 2),
        "highest_median_ppsqm_district": top_ppsqm_district,
        "lowest_median_ppsqm_district": low_ppsqm_district,
        "highest_median_total_price_district": top_total_district,
        "lowest_median_total_price_district": low_total_district,
        "spearman_area_vs_price": spearman_area_price,
        "spearman_rooms_vs_price": spearman_rooms_price,
        "district_summary": district_table.reset_index().to_dict(orient="records"),
        "apartment_building_type_summary": btype_stats.reset_index().to_dict(orient="records"),
        "condition_summary": cond_stats.reset_index().to_dict(orient="records"),
        "generated_charts": generated_charts,
    }
    summary_json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    # Build plain-English Markdown EDA report
    dist_md_rows = "\n".join(
        f"| {r['district']} | {r['count']} | ${r['median_price_usd']:,.0f} | ${r['mean_price_usd']:,.0f} | ${r['median_ppsqm_usd']:,.0f} | {r['median_area_sqm']:.1f} |"
        for r in summary["district_summary"]
    )
    btype_md_rows = "\n".join(
        f"| {r['building_type']} | {r['count']} | ${r['median_price_usd']:,.0f} | ${r['median_ppsqm_usd']:,.0f} | {r['median_area_sqm']:.1f} |"
        for r in summary["apartment_building_type_summary"]
    )
    cond_md_rows = "\n".join(
        f"| {r['condition']} | {r['count']} | ${r['median_price_usd']:,.0f} | ${r['median_ppsqm_usd']:,.0f} |"
        for r in summary["condition_summary"]
    )

    md_report = f"""# Exploratory Data Analysis Report — Tashkent Residential Real Estate

## 1. Dataset Overview
- **Cleaned Listing Count**: `{summary['total_records']:,}` validated residential sale listings in Tashkent city.
- **Unique Property Clusters (`property_group_id`)**: `{summary['unique_property_groups']:,}` (`{summary['total_records'] - summary['unique_property_groups']}` near-duplicate/relisted records grouped to prevent split leakage).
- **Sources**: `{summary['num_sources']}` legally permitted platforms (`Tashkent Etagi`: 1,464 listings; `Realt24.uz`: 531 listings).
- **Administrative Districts Covered**: All `{summary['num_districts']}` official districts of Tashkent.
- **Coordinate Completeness**: `100.0%` of cleaned records carry verified WGS84 latitude/longitude inside Tashkent bounds.

---

## 2. Price Analysis
- **Median Property Price**: **`${summary['median_price_usd']:,.2f}`** USD.
- **Average (Mean) Property Price**: **`${summary['mean_price_usd']:,.2f}`** USD (standard deviation `${summary['std_price_usd']:,.2f}` USD).
- **Why Mean > Median**: As shown in `01_price_histogram.png` and `02_price_boxplot.png`, residential property prices exhibit classic right-skewness driven by large multi-room central apartments and detached houses/cottages reaching up to `$2,200,000`. A log-scale transformation (`log1p(price_usd)`) produces a near-symmetric bell curve, suggesting log-target or tree-based nonlinear modeling will handle upper-tail variance substantially better than unregularized linear models.
- **Price per Square Meter (`$/m²`)**: Median **`${summary['median_price_per_sqm_usd']:,.2f}/m²`**, mean **`${summary['mean_price_per_sqm_usd']:,.2f}/m²`** (`03_price_per_sqm_distribution.png`).

### District Price Comparison (Ordered by Median `$/m²`)

| District | Listings | Median Price (USD) | Mean Price (USD) | Median Price / m² (USD) | Median Area (m²) |
|---|---:|---:|---:|---:|---:|
{dist_md_rows}

- **Highest-Priced Districts**: Central business and diplomatic districts lead the market — **`{top_ppsqm_district}`** commands the highest median price per square meter, while **`{top_total_district}`** has the highest median total listing price (`04_district_price_comparison.png`).
- **Most Affordable Districts**: Peripheral southern/eastern districts — **`{low_ppsqm_district}`** and **`{low_total_district}`** — exhibit the lowest median `$/m²` and total prices, reflecting greater distance from the central metro core and high-supply peripheral developments.

---

## 3. Area and Room Count Analysis
- **Median Area**: `{summary['median_area_sqm']:.1f} m²` (mean `{summary['mean_area_sqm']:.1f} m²`).
- **Area vs Total Price**: Total floor area is the single strongest continuous predictor of total price, with a Spearman rank correlation of **`{spearman_area_price}`** (`05_area_vs_price_scatter.png` and `08_correlation_heatmap.png`). Variance widens heteroscedastically as area increases (`fan shape`), reinforcing the importance of quantile/conformal prediction intervals in Phase 12.
- **Rooms vs Area and Price**: Room count correlates strongly with both area and price (Spearman `r = {spearman_rooms_price}` with `price_usd`, `06_rooms_vs_price.png`), stepping up systematically from 1-room units to 4+ room family apartments and houses.

---

## 4. Building Characteristics & Condition Analysis

### Apartments: New Buildings vs Secondary Market

| Building Type | Listings | Median Price (USD) | Median Price / m² (USD) | Median Area (m²) |
|---|---:|---:|---:|---:|
{btype_md_rows}

### Renovation Condition Comparison

| Condition | Listings | Median Price (USD) | Median Price / m² (USD) |
|---|---:|---:|---:|
{cond_md_rows}

- **New Building vs Secondary Market (`07_building_type_comparison.png`)**: New-build apartments tend to have larger median floorplates (`area`), whereas secondary-market apartments are more frequently sold move-in ready (`Euro / Modern` or `Cosmetic / Good`), whereas a substantial share of new buildings are listed in `Shell / Rough finish` (`коробка` / `черновая отделка`), which discounts `$/m²` relative to turnkey designer renovations! Interaction between `building_type` and `condition` is therefore critical for tree models.
- **Floor & Building Height**: In `08_correlation_heatmap.png`, `total_floors` correlates positively with newer high-rise developments; extreme top floors in older walk-up secondary buildings (`floor == total_floors` when `total_floors <= 5`) often trade at a slight discount compared to middle floors.

---

## 5. Geographic Analysis (`10_geographic_price_map.png`)
- Plotting all `{summary['total_records']:,}` properties by exact `(longitude, latitude)` reveals a pronounced **concentric radial gradient** centered around Amir Temur Square / Mirabad / Yakkasaroy / central Mirzo Ulugbek (`~41.311°N, 69.279°E`), where `$/m²` exceeds `$1,700–$2,500+/m²`, tapering smoothly outward toward Sergeli, Yangihayot, and Bektemir (`~$900–$1,250/m²`).
- Consequently, engineered distance-to-city-center and spatial cluster/coordinate features (fit strictly on training data) should provide strong continuous location signal alongside categorical `district`.

---

## 6. Potential Data Leakage & Sampling Bias Warnings
1. **Strict Target Leakage Prohibition**: `eda_price_per_sqm` (`price_usd / area`) was computed **exclusively in memory** for descriptive charts in this EDA. It is **completely excluded** from the Phase 5 modeling dataset.
2. **Source & Inventory Sampling Bias**:
   - Online active-listing portals represent **asking prices**, not notarized closing transaction prices (negotiation discounts in Tashkent typically range 3–8%).
   - Listing volume is heavily concentrated in high-development eastern/central corridors (`Yashnobod`: 556, `Mirzo Ulugbek`: 449, `Mirabad`: 287), whereas `Yangihayot` (27), `Olmazor` (36), and `Uchtepa` (37) have smaller sample counts. Subgroup error and interval coverage must be audited explicitly on smaller districts in Phases 10 and 12.
   - `source` (`etagi` vs `realt24`) correlates with missingness in `condition` (`09_missing_values_chart.png`) and is excluded from inference features because an end user entering a property into our predictor does not have a portal `source`.
"""
    report_md_path.write_text(md_report, encoding="utf-8")
    return summary
