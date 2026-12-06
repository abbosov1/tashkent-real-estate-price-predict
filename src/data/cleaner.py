"""Phase 3 Data Quality Audit and Repeatable Data Cleaning Pipeline."""

from __future__ import annotations

import hashlib
import json
import logging
import math
from datetime import UTC, datetime
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.config import (
    DATA_REPORTS_DIR,
    INTERIM_DATA_DIR,
    REPORTS_DIR,
    TASHKENT_DISTRICTS,
    TASHKENT_LAT_BOUNDS,
    TASHKENT_LON_BOUNDS,
)
from src.data_collection.fx_rates import fetch_cbu_usd_uzs_rate

logger = logging.getLogger(__name__)

# Domain-grounded data-error bounds for Tashkent residential sales (not luxury truncation!)
MIN_PLAUSIBLE_SALE_PRICE_USD = 8_000.0
MAX_PLAUSIBLE_SALE_PRICE_USD = 5_000_000.0
MIN_PLAUSIBLE_PRICE_PER_SQM_USD = 250.0
MAX_PLAUSIBLE_PRICE_PER_SQM_USD = 8_500.0
MIN_PLAUSIBLE_AREA_SQM = 12.0
MAX_PLAUSIBLE_AREA_SQM = 1_500.0


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in meters between two WGS84 coordinates."""
    r_earth = 6_371_000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return 2.0 * r_earth * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


class _UnionFind:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))

    def find(self, i: int) -> int:
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def union(self, i: int, j: int) -> None:
        ri, rj = self.find(i), self.find(j)
        if ri != rj:
            if ri < rj:
                self.parent[rj] = ri
            else:
                self.parent[ri] = rj


def detect_duplicates_and_property_groups(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    """
    1. Remove exact and high-confidence cross-source duplicate listings.
    2. Assign `property_group_id` to relisted / near-identical properties without merging
       distinct units that merely share similar price and area.
    """
    if df.empty:
        empty = df.copy()
        empty["property_group_id"] = pd.Series(dtype="string")
        return empty, df.copy(), {"exact_id_or_url": 0, "exact_field_combo": 0, "cross_source_identical": 0}

    work = df.reset_index(drop=True).copy()
    # Completeness score so we retain the most informative record when dropping true duplicates
    completeness = (
        work["rooms"].notna().astype(int)
        + work["floor"].notna().astype(int)
        + work["total_floors"].notna().astype(int)
        + work["latitude"].notna().astype(int)
        + (work["condition"].fillna("Unknown") != "Unknown").astype(int)
        + work["published_at"].notna().astype(int)
    )
    work["_completeness"] = completeness
    work = work.sort_values(
        by=["_completeness", "published_at", "listing_id"],
        ascending=[False, False, True],
        na_position="last",
    ).reset_index(drop=True)

    dropped_rows: list[dict[str, Any]] = []
    dup_counts = {"exact_id_or_url": 0, "exact_field_combo": 0, "cross_source_identical": 0}

    # Pass 1: Exact (source, listing_id) or listing_url
    seen_keys: set[tuple[str, str]] = set()
    seen_urls: set[str] = set()
    keep_mask = np.ones(len(work), dtype=bool)

    for idx, row in work.iterrows():
        skey = (str(row["source"]), str(row["listing_id"]))
        url = str(row["listing_url"])
        if skey in seen_keys or url in seen_urls:
            keep_mask[idx] = False
            rec = row.drop(labels=["_completeness"]).to_dict()
            rec["rejection_stage"] = "duplicate_exact_id_or_url"
            dropped_rows.append(rec)
            dup_counts["exact_id_or_url"] += 1
        else:
            seen_keys.add(skey)
            seen_urls.add(url)

    work = work[keep_mask].reset_index(drop=True)

    # Pass 2: High-confidence identical listing (same district, property_type, rooms, floor,
    # total_floors, area within 0.4 m², price within 1.5%, AND coordinate distance <= 35m when both known)
    keep_mask2 = np.ones(len(work), dtype=bool)
    by_bucket: dict[tuple[Any, ...], list[int]] = {}
    for idx, row in work.iterrows():
        bucket = (
            row["district"],
            row["property_type"],
            int(row["rooms"]) if pd.notna(row["rooms"]) else None,
            int(row["floor"]) if pd.notna(row["floor"]) else None,
        )
        candidates = by_bucket.get(bucket, [])
        is_dup = False
        reason_tag = ""
        for prev_idx in candidates:
            prev = work.loc[prev_idx]
            if bucket[2] is None or bucket[3] is None:
                continue
            tf1 = int(row["total_floors"]) if pd.notna(row["total_floors"]) else None
            tf2 = int(prev["total_floors"]) if pd.notna(prev["total_floors"]) else None
            if tf1 is not None and tf2 is not None and tf1 != tf2:
                continue

            area_diff = abs(float(row["area"]) - float(prev["area"]))
            price_rel = abs(float(row["price_usd"]) - float(prev["price_usd"])) / max(
                float(row["price_usd"]), float(prev["price_usd"]), 1.0
            )
            both_coords = (
                pd.notna(row["latitude"])
                and pd.notna(row["longitude"])
                and pd.notna(prev["latitude"])
                and pd.notna(prev["longitude"])
            )
            if both_coords:
                dist_m = haversine_meters(
                    float(row["latitude"]),
                    float(row["longitude"]),
                    float(prev["latitude"]),
                    float(prev["longitude"]),
                )
                if dist_m <= 35.0 and area_diff <= 0.5 and price_rel <= 0.015:
                    is_dup = True
                    reason_tag = (
                        "duplicate_cross_source_identical"
                        if row["source"] != prev["source"]
                        else "duplicate_exact_field_combo"
                    )
                    break
            else:
                # Without coordinates, require exact area, exact price, and matching total_floors
                if tf1 is not None and tf1 == tf2 and area_diff == 0.0 and price_rel == 0.0:
                    is_dup = True
                    reason_tag = "duplicate_exact_field_combo"
                    break

        if is_dup:
            keep_mask2[idx] = False
            rec = row.drop(labels=["_completeness"]).to_dict()
            rec["rejection_stage"] = reason_tag
            dropped_rows.append(rec)
            if reason_tag == "duplicate_cross_source_identical":
                dup_counts["cross_source_identical"] += 1
            else:
                dup_counts["exact_field_combo"] += 1
        else:
            by_bucket.setdefault(bucket, []).append(idx)

    deduped = work[keep_mask2].drop(columns=["_completeness"]).reset_index(drop=True)

    # Pass 3: Assign `property_group_id` for relisted or likely same-unit clusters
    # so GroupShuffleSplit / GroupKFold keeps near-duplicates in the same split
    # WITHOUT deleting distinct units in the same complex.
    n = len(deduped)
    uf = _UnionFind(n)
    district_groups: dict[str, list[int]] = {}
    for idx, d_val in enumerate(deduped["district"]):
        district_groups.setdefault(str(d_val), []).append(idx)

    areas = deduped["area"].to_numpy(dtype=float)
    prices = deduped["price_usd"].to_numpy(dtype=float)
    rooms_arr = deduped["rooms"].to_numpy()
    floors_arr = deduped["floor"].to_numpy()
    lats = deduped["latitude"].to_numpy(dtype=float)
    lons = deduped["longitude"].to_numpy(dtype=float)
    descs = deduped["description"].fillna("").astype(str).tolist()

    for indices in district_groups.values():
        m = len(indices)
        for a_pos in range(m):
            i = indices[a_pos]
            for b_pos in range(a_pos + 1, m):
                j = indices[b_pos]
                # Require compatible room count if both known
                if pd.notna(rooms_arr[i]) and pd.notna(rooms_arr[j]) and rooms_arr[i] != rooms_arr[j]:
                    continue
                # Require compatible floor if both known
                if pd.notna(floors_arr[i]) and pd.notna(floors_arr[j]) and floors_arr[i] != floors_arr[j]:
                    continue
                area_diff = abs(areas[i] - areas[j])
                if area_diff > 2.0:
                    continue

                linked = False
                if not (np.isnan(lats[i]) or np.isnan(lats[j])):
                    dist = haversine_meters(lats[i], lons[i], lats[j], lons[j])
                    price_rel = abs(prices[i] - prices[j]) / max(prices[i], prices[j], 1.0)
                    if dist <= 75.0 and area_diff <= 1.5 and price_rel <= 0.12:
                        linked = True

                if not linked and len(descs[i]) >= 45 and len(descs[j]) >= 45:
                    if SequenceMatcher(None, descs[i][:300], descs[j][:300]).ratio() >= 0.88:
                        linked = True

                if linked:
                    uf.union(i, j)

    group_ids: list[str] = []
    root_to_gid: dict[int, str] = {}
    for idx in range(n):
        root = uf.find(idx)
        if root not in root_to_gid:
            anchor = deduped.loc[root]
            raw_gid = f"{anchor['district']}_{anchor['source']}_{anchor['listing_id']}"
            root_to_gid[root] = "grp_" + hashlib.sha1(raw_gid.encode("utf-8")).hexdigest()[:12]
        group_ids.append(root_to_gid[root])

    deduped["property_group_id"] = group_ids
    dropped_df = pd.DataFrame(dropped_rows)
    return deduped, dropped_df, dup_counts


def clean_and_audit_listings(
    df_raw: pd.DataFrame,
    usd_to_uzs_rate: float,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Execute reproducible Phase 3 data quality audit and cleaning transformations."""
    initial_count = len(df_raw)
    work = df_raw.copy()

    rejected_records: list[dict[str, Any]] = []
    rule_rejection_counts: dict[str, int] = {}

    def _reject_rows(mask: pd.Series, reason: str) -> None:
        nonlocal work
        bad = work[mask].copy()
        if not bad.empty:
            bad["rejection_stage"] = reason
            rejected_records.extend(bad.to_dict(orient="records"))
            rule_rejection_counts[reason] = rule_rejection_counts.get(reason, 0) + len(bad)
            work = work[~mask].reset_index(drop=True)

    # 1. Price & currency validation (keep original price & currency, verify conversion consistency)
    _reject_rows(
        work["price_usd"].isna() | (work["price_usd"] <= 0) | work["currency"].isna(),
        "missing_or_invalid_price_currency",
    )
    # Re-verify UZS/USD consistency using documented exchange rate
    usd_mask = work["currency"] == "USD"
    uzs_mask = work["currency"] == "UZS"
    work.loc[usd_mask, "price_usd"] = work.loc[usd_mask, "price"].round(2)
    work.loc[usd_mask, "price_uzs"] = (work.loc[usd_mask, "price"] * usd_to_uzs_rate).round(2)
    work.loc[uzs_mask, "price_uzs"] = work.loc[uzs_mask, "price"].round(2)
    work.loc[uzs_mask, "price_usd"] = (work.loc[uzs_mask, "price"] / usd_to_uzs_rate).round(2)

    _reject_rows(
        (work["price_usd"] < MIN_PLAUSIBLE_SALE_PRICE_USD)
        | (work["price_usd"] > MAX_PLAUSIBLE_SALE_PRICE_USD),
        "implausible_total_sale_price_usd",
    )

    # 2. Area validation
    _reject_rows(
        work["area"].isna()
        | (work["area"] < MIN_PLAUSIBLE_AREA_SQM)
        | (work["area"] > MAX_PLAUSIBLE_AREA_SQM),
        "missing_or_implausible_area_sqm",
    )

    # 3. Domain price-per-sqm sanity check (audit only — never persisted as modeling feature!)
    audit_ppsqm = work["price_usd"] / work["area"]
    _reject_rows(
        (audit_ppsqm < MIN_PLAUSIBLE_PRICE_PER_SQM_USD)
        | (audit_ppsqm > MAX_PLAUSIBLE_PRICE_PER_SQM_USD),
        "implausible_price_per_sqm_error",
    )

    # 4. Feature validation: district, rooms, floor, total_floors, coordinates
    _reject_rows(
        work["district"].isna() | (~work["district"].isin(TASHKENT_DISTRICTS)),
        "invalid_or_missing_tashkent_district",
    )

    # Uzbekistan residential floor convention: floors are 1-indexed (1..total_floors).
    # Non-positive floors (-1, 0) represent basement/semi-basement commercial/non-standard spaces.
    _reject_rows(
        work["floor"].notna() & ((work["floor"] < 1) | (work["floor"] > 55)),
        "non_standard_or_invalid_floor",
    )
    _reject_rows(
        work["total_floors"].notna() & ((work["total_floors"] < 1) | (work["total_floors"] > 55)),
        "invalid_total_floors",
    )
    _reject_rows(
        work["floor"].notna() & work["total_floors"].notna() & (work["floor"] > work["total_floors"]),
        "floor_exceeds_total_floors",
    )
    _reject_rows(
        work["rooms"].notna() & ((work["rooms"] < 1) | (work["rooms"] > 15)),
        "invalid_room_count",
    )
    # Catch physically impossible room-to-area combinations (< 6.5 m² gross area per room)
    _reject_rows(
        work["rooms"].notna() & ((work["area"] / work["rooms"].astype(float)) < 6.5),
        "impossible_area_per_room_ratio",
    )

    # Coordinate bounds check (nullify out-of-city GPS glitches if partial, reject if invalid)
    has_lat = work["latitude"].notna()
    has_lon = work["longitude"].notna()
    partial_coord = has_lat != has_lon
    if partial_coord.any():
        work.loc[partial_coord, ["latitude", "longitude"]] = np.nan

    coord_present = work["latitude"].notna() & work["longitude"].notna()
    out_of_bounds_coord = coord_present & (
        (work["latitude"] < TASHKENT_LAT_BOUNDS[0])
        | (work["latitude"] > TASHKENT_LAT_BOUNDS[1])
        | (work["longitude"] < TASHKENT_LON_BOUNDS[0])
        | (work["longitude"] > TASHKENT_LON_BOUNDS[1])
    )
    _reject_rows(out_of_bounds_coord, "coordinates_outside_tashkent_bounds")

    # Standardize categorical unknowns explicitly without leaking statistics
    work["building_type"] = work["building_type"].fillna("Unknown").replace("", "Unknown")
    work["condition"] = work["condition"].fillna("Unknown").replace("", "Unknown")
    work["property_type"] = work["property_type"].fillna("Apartment")

    # 5. Deduplication & near-duplicate property grouping
    cleaned_df, dup_dropped_df, dup_counts = detect_duplicates_and_property_groups(work)
    if not dup_dropped_df.empty:
        rejected_records.extend(dup_dropped_df.to_dict(orient="records"))

    # Enforce clean nullable schema dtypes
    for int_col in ("rooms", "floor", "total_floors"):
        cleaned_df[int_col] = pd.to_numeric(cleaned_df[int_col], errors="coerce").astype("Int64")
    for float_col in ("price", "price_usd", "price_uzs", "area", "latitude", "longitude"):
        cleaned_df[float_col] = pd.to_numeric(cleaned_df[float_col], errors="coerce").astype("float64")

    # 6. Compute statistical outlier & missingness diagnostics (keeping legitimate luxury properties!)
    q1_p, q3_p = float(cleaned_df["price_usd"].quantile(0.25)), float(cleaned_df["price_usd"].quantile(0.75))
    iqr_p = q3_p - q1_p
    p99_price = float(cleaned_df["price_usd"].quantile(0.99))
    p01_price = float(cleaned_df["price_usd"].quantile(0.01))
    iqr_upper_price = q3_p + 1.5 * iqr_p

    q1_a, q3_a = float(cleaned_df["area"].quantile(0.25)), float(cleaned_df["area"].quantile(0.75))
    iqr_a = q3_a - q1_a
    iqr_upper_area = q3_a + 1.5 * iqr_a

    missing_overall: dict[str, dict[str, float | int]] = {}
    missing_by_source: dict[str, dict[str, float]] = {}
    audit_cols = [
        "price_usd",
        "area",
        "rooms",
        "district",
        "floor",
        "total_floors",
        "building_type",
        "property_type",
        "condition",
        "latitude",
        "longitude",
        "published_at",
    ]
    for col in audit_cols:
        if col in ("building_type", "condition"):
            miss_mask = cleaned_df[col].isna() | (cleaned_df[col] == "Unknown")
        else:
            miss_mask = cleaned_df[col].isna()
        missing_overall[col] = {
            "missing_or_unknown_count": int(miss_mask.sum()),
            "missing_or_unknown_pct": round(float(miss_mask.mean() * 100.0), 2) if len(cleaned_df) else 0.0,
        }

    for src_name, sdf in cleaned_df.groupby("source"):
        missing_by_source[str(src_name)] = {}
        for col in audit_cols:
            if col in ("building_type", "condition"):
                mm = sdf[col].isna() | (sdf[col] == "Unknown")
            else:
                mm = sdf[col].isna()
            missing_by_source[str(src_name)][col] = round(float(mm.mean() * 100.0), 2)

    audit_report: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "exchange_rate_usd_to_uzs": usd_to_uzs_rate,
        "before_cleaning": {
            "row_count": initial_count,
            "price_usd_min": float(df_raw["price_usd"].min()) if initial_count else None,
            "price_usd_median": float(df_raw["price_usd"].median()) if initial_count else None,
            "price_usd_max": float(df_raw["price_usd"].max()) if initial_count else None,
            "area_min": float(df_raw["area"].min()) if initial_count else None,
            "area_median": float(df_raw["area"].median()) if initial_count else None,
            "area_max": float(df_raw["area"].max()) if initial_count else None,
        },
        "after_cleaning": {
            "row_count": len(cleaned_df),
            "unique_property_groups": int(cleaned_df["property_group_id"].nunique()),
            "clustered_near_duplicates": int(len(cleaned_df) - cleaned_df["property_group_id"].nunique()),
            "source_counts": {str(k): int(v) for k, v in cleaned_df["source"].value_counts().items()},
            "district_counts": {str(k): int(v) for k, v in cleaned_df["district"].value_counts().items()},
            "price_usd_min": round(float(cleaned_df["price_usd"].min()), 2) if len(cleaned_df) else None,
            "price_usd_p01": round(p01_price, 2) if len(cleaned_df) else None,
            "price_usd_median": round(float(cleaned_df["price_usd"].median()), 2) if len(cleaned_df) else None,
            "price_usd_mean": round(float(cleaned_df["price_usd"].mean()), 2) if len(cleaned_df) else None,
            "price_usd_p99": round(p99_price, 2) if len(cleaned_df) else None,
            "price_usd_max": round(float(cleaned_df["price_usd"].max()), 2) if len(cleaned_df) else None,
            "area_min": round(float(cleaned_df["area"].min()), 2) if len(cleaned_df) else None,
            "area_median": round(float(cleaned_df["area"].median()), 2) if len(cleaned_df) else None,
            "area_max": round(float(cleaned_df["area"].max()), 2) if len(cleaned_df) else None,
        },
        "duplicate_audit": dup_counts,
        "rule_rejection_counts": rule_rejection_counts,
        "total_rejected_or_deduplicated": len(rejected_records),
        "outlier_diagnostics_retained_luxury": {
            "price_iqr_upper_fence_usd": round(iqr_upper_price, 2),
            "retained_above_price_iqr_fence": int((cleaned_df["price_usd"] > iqr_upper_price).sum()),
            "area_iqr_upper_fence_sqm": round(iqr_upper_area, 2),
            "retained_above_area_iqr_fence": int((cleaned_df["area"] > iqr_upper_area).sum()),
            "policy": (
                "Only clear data-entry errors (<$8k, >$5M, <$250/m², >$8,500/m², <12m², >1,500m²) "
                "were excluded; legitimate luxury apartments and houses above the 1.5*IQR fence were preserved."
            ),
        },
        "missingness_overall": missing_overall,
        "missingness_pct_by_source": missing_by_source,
        "imputation_policy": {
            "numeric_features": "Preserved as nullable NA in cleaned dataset; median imputation + missingness indicators fit strictly on training split during modeling.",
            "categorical_features": "Explicit 'Unknown' category assigned when condition or building_type is unavailable.",
            "coordinates": "Never invented; missing coordinates handled via district-centroid fallback fit strictly on training data or missingness indicator.",
        },
    }

    rejected_df = pd.DataFrame(rejected_records)
    return cleaned_df, rejected_df, audit_report


def run_cleaning_pipeline(
    input_parquet: Path = INTERIM_DATA_DIR / "collected_listings.parquet",
    output_parquet: Path = INTERIM_DATA_DIR / "cleaned_listings.parquet",
    rejected_parquet: Path = INTERIM_DATA_DIR / "cleaning_rejected_listings.parquet",
    json_report_path: Path = DATA_REPORTS_DIR / "data_quality_audit.json",
    md_report_path: Path = REPORTS_DIR / "data_quality_report.md",
) -> dict[str, Any]:
    """Run full Phase 3 cleaning pipeline and emit Parquet + JSON + Markdown audit reports."""
    df_raw = pd.read_parquet(input_parquet)
    fx = fetch_cbu_usd_uzs_rate()
    cleaned_df, rejected_df, audit = clean_and_audit_listings(df_raw, usd_to_uzs_rate=fx.rate)

    output_parquet.parent.mkdir(parents=True, exist_ok=True)
    cleaned_df.to_parquet(output_parquet, index=False)
    if not rejected_df.empty:
        rejected_df.to_parquet(rejected_parquet, index=False)

    sha256 = hashlib.sha256(output_parquet.read_bytes()).hexdigest()
    audit["cleaned_parquet_sha256"] = sha256
    audit["exchange_rate_official_date"] = fx.official_date

    json_report_path.parent.mkdir(parents=True, exist_ok=True)
    json_report_path.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")

    # Render human-readable Markdown report
    bef = audit["before_cleaning"]
    aft = audit["after_cleaning"]
    miss_rows = "\n".join(
        f"| `{col}` | {stats['missing_or_unknown_count']} | {stats['missing_or_unknown_pct']}% |"
        for col, stats in audit["missingness_overall"].items()
    )
    rej_rows = (
        "\n".join(f"| `{k}` | {v} |" for k, v in audit["rule_rejection_counts"].items())
        or "| *(none)* | 0 |"
    )
    dup_rows = "\n".join(f"| `{k}` | {v} |" for k, v in audit["duplicate_audit"].items())

    md_text = f"""# Data Quality Audit and Cleaning Report

- **Generated At**: `{audit['generated_at']}`
- **Official Exchange Rate**: `1 USD = {fx.rate} UZS` (Central Bank of Uzbekistan, `{fx.official_date}`)
- **Cleaned Dataset Checksum (`SHA-256`)**: `{sha256}`

## 1. Before vs After Comparison

| Metric | Before Cleaning | After Cleaning |
|---|---:|---:|
| Total Records | {bef['row_count']} | {aft['row_count']} |
| Unique Property Clusters (`property_group_id`) | — | {aft['unique_property_groups']} |
| Min Price (USD) | ${bef['price_usd_min']:,.2f} | ${aft['price_usd_min']:,.2f} |
| Median Price (USD) | ${bef['price_usd_median']:,.2f} | ${aft['price_usd_median']:,.2f} |
| Max Price (USD) | ${bef['price_usd_max']:,.2f} | ${aft['price_usd_max']:,.2f} |
| Min Area (m²) | {bef['area_min']:.1f} | {aft['area_min']:.1f} |
| Median Area (m²) | {bef['area_median']:.1f} | {aft['area_median']:.1f} |
| Max Area (m²) | {bef['area_max']:.1f} | {aft['area_max']:.1f} |

## 2. Duplicate & Relisted Property Audit

| Duplicate Category | Count |
|---|---:|
{dup_rows}
| Near-duplicate / relisted cluster links (`property_group_id`) | {aft['clustered_near_duplicates']} |

> Distinct units that merely have similar prices and areas are **never** merged; only exact or `<35m` GPS + `<0.5 m²` + `<1.5%` price identical listings are deduplicated, while relisted/near-identical candidates share `property_group_id` to prevent train/test split leakage.

## 3. Domain Validation & Rejected Records Summary

| Rejection Rule | Excluded Rows |
|---|---:|
{rej_rows}

- Floor numbering convention: Uzbekistan residential buildings use 1-indexed above-ground floors (`1 <= floor <= total_floors`); semi-basement (`<= 0`) and inverted (`floor > total_floors`) entries are excluded.

## 4. Missingness Audit (`Cleaned Dataset`)

| Feature | Missing / `Unknown` Count | Missing / `Unknown` % |
|---|---:|---:|
{miss_rows}

## 5. Outlier Diagnostics & Luxury Preservation Policy

- **1.5 × IQR Upper Price Fence**: `${audit['outlier_diagnostics_retained_luxury']['price_iqr_upper_fence_usd']:,.2f}` (`{audit['outlier_diagnostics_retained_luxury']['retained_above_price_iqr_fence']}` legitimate upper-tier/luxury properties retained).
- **1.5 × IQR Upper Area Fence**: `{audit['outlier_diagnostics_retained_luxury']['area_iqr_upper_fence_sqm']:.1f} m²` (`{audit['outlier_diagnostics_retained_luxury']['retained_above_area_iqr_fence']}` large residences retained).
- **Policy**: {audit['outlier_diagnostics_retained_luxury']['policy']}
"""
    md_report_path.parent.mkdir(parents=True, exist_ok=True)
    md_report_path.write_text(md_text, encoding="utf-8")
    return audit
