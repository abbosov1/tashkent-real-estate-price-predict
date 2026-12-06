"""Phase 5 tests: verify modeling dataset schema, target definition, and zero data leakage."""

from __future__ import annotations

import json

import pandas as pd

from src.config import DATA_REPORTS_DIR, DOCS_DIR, PROCESSED_DATA_DIR, REPORTS_DIR
from src.data.dataset_builder import (
    FORBIDDEN_LEAKAGE_COLUMNS,
    MODEL_FEATURES,
    SPLIT_METADATA_COLUMNS,
    TARGET_COLUMN,
    run_leakage_audit,
)


def test_feature_set_has_zero_target_or_id_leakage() -> None:
    overlap = set(MODEL_FEATURES) & FORBIDDEN_LEAKAGE_COLUMNS
    assert len(overlap) == 0, f"Leakage columns found in MODEL_FEATURES: {overlap}"
    assert "price_per_sqm" not in MODEL_FEATURES
    assert "price_uzs" not in MODEL_FEATURES
    assert "listing_id" not in MODEL_FEATURES
    assert "source" not in MODEL_FEATURES


def test_modeling_dataset_and_documentation_artifacts() -> None:
    parquet_path = PROCESSED_DATA_DIR / "modeling_dataset.parquet"
    schema_path = DATA_REPORTS_DIR / "modeling_dataset_schema.json"
    leakage_md = REPORTS_DIR / "leakage_audit_report.md"
    dict_md = DOCS_DIR / "DATA_DICTIONARY.md"

    assert parquet_path.is_file()
    assert schema_path.is_file()
    assert leakage_md.is_file()
    assert dict_md.is_file()

    df = pd.read_parquet(parquet_path)
    manifest = json.loads(schema_path.read_text(encoding="utf-8"))

    assert len(df) == manifest["row_count"]
    assert list(df.columns) == [TARGET_COLUMN, *MODEL_FEATURES, *SPLIT_METADATA_COLUMNS]

    audit = run_leakage_audit(df, MODEL_FEATURES)
    assert audit["passed"] is True

    # Ensure house vs apartment fix is reflected in modeling dataset
    prop_counts = df["property_type"].value_counts().to_dict()
    assert prop_counts.get("Apartment", 0) >= 1800
    assert prop_counts.get("House", 0) >= 40
