"""Phase 5 Dataset Design, Leakage Audit, and Modeling Dataset Builder."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import (
    DATA_REPORTS_DIR,
    INTERIM_DATA_DIR,
    PROCESSED_DATA_DIR,
    REPORTS_DIR,
    TASHKENT_DISTRICTS,
)

TARGET_COLUMN: str = "price_usd"

# Strictly prediction-time-available property features
NUMERIC_FEATURES: tuple[str, ...] = (
    "area",
    "rooms",
    "floor",
    "total_floors",
    "latitude",
    "longitude",
)

CATEGORICAL_FEATURES: tuple[str, ...] = (
    "district",
    "building_type",
    "property_type",
    "condition",
)

MODEL_FEATURES: tuple[str, ...] = NUMERIC_FEATURES + CATEGORICAL_FEATURES

# Partitioning metadata columns retained in modeling_dataset.parquet ONLY for Phase 6 splitting
SPLIT_METADATA_COLUMNS: tuple[str, ...] = (
    "property_group_id",
    "published_at",
    "source",
)

# Forbidden columns that must NEVER appear in MODEL_FEATURES (target leakage / IDs / post-hoc)
FORBIDDEN_LEAKAGE_COLUMNS: frozenset[str] = frozenset(
    {
        "listing_id",
        "listing_url",
        "title",
        "price",
        "currency",
        "price_usd",
        "price_uzs",
        "price_per_sqm",
        "eda_price_per_sqm",
        "collected_at",
        "published_at",
        "source",
        "source_hash",
        "description",
        "property_group_id",
    }
)


def run_leakage_audit(df: pd.DataFrame, feature_cols: tuple[str, ...] = MODEL_FEATURES) -> dict[str, Any]:
    """Verify zero target leakage or unavailable post-hoc identifiers in feature set."""
    overlapping_forbidden = sorted(set(feature_cols) & FORBIDDEN_LEAKAGE_COLUMNS)
    missing_features = [c for c in feature_cols if c not in df.columns]

    # Correlation check: ensure no feature has deterministic/near-1.0 correlation with target
    suspicious_correlations: list[dict[str, Any]] = []
    for col in feature_cols:
        if col in NUMERIC_FEATURES and col in df.columns:
            corr_val = abs(float(df[col].astype(float).corr(df[TARGET_COLUMN].astype(float))))
            if corr_val > 0.98:
                suspicious_correlations.append({"feature": col, "pearson_abs": round(corr_val, 4)})

    passed = (
        len(overlapping_forbidden) == 0
        and len(missing_features) == 0
        and len(suspicious_correlations) == 0
        and TARGET_COLUMN in df.columns
        and bool(df[TARGET_COLUMN].notna().all())
        and bool((df[TARGET_COLUMN] > 0).all())
    )
    return {
        "passed": passed,
        "target_column": TARGET_COLUMN,
        "feature_columns": list(feature_cols),
        "numeric_features": list(NUMERIC_FEATURES),
        "categorical_features": list(CATEGORICAL_FEATURES),
        "split_metadata_columns_excluded_from_X": list(SPLIT_METADATA_COLUMNS),
        "overlapping_forbidden_columns": overlapping_forbidden,
        "missing_feature_columns": missing_features,
        "suspicious_near_unity_correlations": suspicious_correlations,
        "excluded_raw_columns": [
            c for c in df.columns if c not in set(feature_cols) | {TARGET_COLUMN} | set(SPLIT_METADATA_COLUMNS)
        ],
    }


def build_modeling_dataset(
    cleaned_parquet: Path = INTERIM_DATA_DIR / "cleaned_listings.parquet",
    output_parquet: Path = PROCESSED_DATA_DIR / "modeling_dataset.parquet",
    schema_json_path: Path = DATA_REPORTS_DIR / "modeling_dataset_schema.json",
    leakage_md_path: Path = REPORTS_DIR / "leakage_audit_report.md",
) -> dict[str, Any]:
    """Create the validated modeling dataset, schema manifest, and leakage audit report."""
    df_clean = pd.read_parquet(cleaned_parquet).copy()

    leakage_audit = run_leakage_audit(df_clean, MODEL_FEATURES)
    if not leakage_audit["passed"]:
        raise ValueError(f"Modeling dataset failed leakage audit: {leakage_audit}")

    keep_columns = [TARGET_COLUMN, *MODEL_FEATURES, *SPLIT_METADATA_COLUMNS]
    model_df = df_clean[keep_columns].copy()

    # Enforce strict canonical dtypes
    model_df[TARGET_COLUMN] = model_df[TARGET_COLUMN].astype("float64")
    for f_col in ("area", "latitude", "longitude"):
        model_df[f_col] = pd.to_numeric(model_df[f_col], errors="coerce").astype("float64")
    for i_col in ("rooms", "floor", "total_floors"):
        model_df[i_col] = pd.to_numeric(model_df[i_col], errors="coerce").astype("Int64")
    for c_col in CATEGORICAL_FEATURES:
        model_df[c_col] = model_df[c_col].fillna("Unknown").astype("string")

    assert set(model_df["district"].unique()).issubset(set(TASHKENT_DISTRICTS))

    output_parquet.parent.mkdir(parents=True, exist_ok=True)
    model_df.to_parquet(output_parquet, index=False)
    sha256 = hashlib.sha256(output_parquet.read_bytes()).hexdigest()

    manifest: dict[str, Any] = {
        "dataset_version": "v1.0.0",
        "created_at": datetime.now(UTC).isoformat(),
        "source_cleaned_parquet": str(cleaned_parquet.name),
        "output_parquet": str(output_parquet.relative_to(output_parquet.parents[2])),
        "sha256": sha256,
        "row_count": len(model_df),
        "unique_property_groups": int(model_df["property_group_id"].nunique()),
        "target": {
            "name": TARGET_COLUMN,
            "unit": "USD",
            "dtype": "float64",
            "min": round(float(model_df[TARGET_COLUMN].min()), 2),
            "median": round(float(model_df[TARGET_COLUMN].median()), 2),
            "mean": round(float(model_df[TARGET_COLUMN].mean()), 2),
            "max": round(float(model_df[TARGET_COLUMN].max()), 2),
        },
        "features": {
            "all": list(MODEL_FEATURES),
            "numeric": list(NUMERIC_FEATURES),
            "categorical": list(CATEGORICAL_FEATURES),
            "supported_districts": list(TASHKENT_DISTRICTS),
            "supported_building_types": sorted(model_df["building_type"].unique().tolist()),
            "supported_property_types": sorted(model_df["property_type"].unique().tolist()),
            "supported_conditions": sorted(model_df["condition"].unique().tolist()),
        },
        "split_metadata_columns": list(SPLIT_METADATA_COLUMNS),
        "leakage_audit": leakage_audit,
    }

    schema_json_path.parent.mkdir(parents=True, exist_ok=True)
    schema_json_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    md_content = f"""# Modeling Dataset Schema & Data Leakage Audit

- **Dataset Version**: `{manifest['dataset_version']}`
- **Created At**: `{manifest['created_at']}`
- **File**: `{manifest['output_parquet']}`
- **SHA-256 Checksum**: `{sha256}`
- **Rows**: `{manifest['row_count']:,}` (`{manifest['unique_property_groups']:,}` unique `property_group_id` clusters)

## 1. Target Definition
- **Target Variable**: `price_usd` (Residential property listing price normalized to USD via official Central Bank of Uzbekistan rate `1 USD = 12,084.47 UZS` as of `05.12.2026`).
- **Range**: `${manifest['target']['min']:,.2f}` – `${manifest['target']['max']:,.2f}` (Median: `${manifest['target']['median']:,.2f}`).

## 2. Prediction-Time Feature Contract (`10 Primary Features`)

| Feature | Type | Unit / Allowed Domain | Prediction-Time Availability |
|---|---|---|---|
| `area` | `float64` | Square meters (`m²`, required `12–1,500`) | User-provided required input |
| `rooms` | `Int64` | Room count (`1–15`, nullable) | User-provided input |
| `district` | `string` | 12 official Tashkent administrative districts | User-provided required input |
| `floor` | `Int64` | Unit floor (`1–55`, nullable for houses) | User-provided input |
| `total_floors` | `Int64` | Building total floors (`1–55`, `>= floor`, nullable) | User-provided input |
| `building_type` | `string` | `New building`, `Secondary`, `Unknown` | User-provided input |
| `property_type` | `string` | `Apartment`, `House`, `Townhouse` | User-provided input |
| `condition` | `string` | `Euro / Modern`, `Cosmetic / Good`, `Shell / Rough finish`, `Needs renovation`, `Unknown` | User-provided optional input |
| `latitude` | `float64` | WGS84 `41.15–41.45` (optional at inference; fallback to training district centroid) | Optional user input |
| `longitude` | `float64` | WGS84 `69.10–69.48` (optional at inference; fallback to training district centroid) | Optional user input |

## 3. Formal Data Leakage Audit (`PASSED = {leakage_audit['passed']}`)
- **Excluded Identifiers & Metadata**: `listing_id`, `listing_url`, `title`, `description`, `collected_at`, `source_hash` are stripped from `modeling_dataset.parquet`.
- **Excluded Target-Derived Variables**: `price`, `currency`, `price_uzs`, and `price_per_sqm` (`price_usd / area`) are strictly prohibited from `MODEL_FEATURES`.
- **Split-Only Partition Metadata**: `property_group_id`, `published_at`, and `source` are retained in Parquet solely for Phase 6 group-aware and temporal splitting and are never passed into `X`.
"""
    leakage_md_path.parent.mkdir(parents=True, exist_ok=True)
    leakage_md_path.write_text(md_content, encoding="utf-8")
    return manifest
