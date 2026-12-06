"""Phase 6 tests: verify group-disjoint splits, reproducibility, temporal ordering, and LODO."""

from __future__ import annotations

import json

import pandas as pd

from src.config import DATA_REPORTS_DIR, PROCESSED_DATA_DIR, REPORTS_DIR
from src.data.splitter import (
    create_group_stratified_splits,
    get_geographic_holdout_splits,
    get_group_cv_splits,
)


def test_primary_splits_have_zero_group_leakage_and_cover_all_districts() -> None:
    train_df = pd.read_parquet(PROCESSED_DATA_DIR / "train.parquet")
    val_df = pd.read_parquet(PROCESSED_DATA_DIR / "val.parquet")
    test_df = pd.read_parquet(PROCESSED_DATA_DIR / "test.parquet")

    g_tr = set(train_df["property_group_id"])
    g_va = set(val_df["property_group_id"])
    g_te = set(test_df["property_group_id"])

    assert len(g_tr & g_va) == 0
    assert len(g_tr & g_te) == 0
    assert len(g_va & g_te) == 0

    assert train_df["district"].nunique() == 12
    assert val_df["district"].nunique() == 12
    assert test_df["district"].nunique() == 12


def test_split_reproducibility_and_cv_group_isolation() -> None:
    full_df = pd.read_parquet(PROCESSED_DATA_DIR / "modeling_dataset.parquet")
    tr1, va1, te1 = create_group_stratified_splits(full_df, seed=42)
    tr2, va2, te2 = create_group_stratified_splits(full_df, seed=42)
    assert tr1["property_group_id"].tolist() == tr2["property_group_id"].tolist()
    assert va1["property_group_id"].tolist() == va2["property_group_id"].tolist()
    assert te1["property_group_id"].tolist() == te2["property_group_id"].tolist()

    cv_folds = get_group_cv_splits(tr1, n_splits=5, seed=42)
    assert len(cv_folds) == 5
    for fold_tr, fold_va in cv_folds:
        fg_tr = set(tr1.iloc[fold_tr]["property_group_id"])
        fg_va = set(tr1.iloc[fold_va]["property_group_id"])
        assert len(fg_tr & fg_va) == 0


def test_temporal_and_geographic_splits_and_reports() -> None:
    t_tr = pd.read_parquet(PROCESSED_DATA_DIR / "temporal_train.parquet")
    t_va = pd.read_parquet(PROCESSED_DATA_DIR / "temporal_val.parquet")
    t_te = pd.read_parquet(PROCESSED_DATA_DIR / "temporal_test.parquet")

    assert len(t_tr) > 250 and len(t_va) > 40 and len(t_te) > 40
    assert set(t_tr["property_group_id"]).isdisjoint(set(t_va["property_group_id"]))
    assert set(t_tr["property_group_id"]).isdisjoint(set(t_te["property_group_id"]))
    assert set(t_va["property_group_id"]).isdisjoint(set(t_te["property_group_id"]))

    # Verify earliest publication date in temporal test >= earliest in temporal train
    min_tr_groups = t_tr.groupby("property_group_id")["published_at"].min()
    min_va_groups = t_va.groupby("property_group_id")["published_at"].min()
    min_te_groups = t_te.groupby("property_group_id")["published_at"].min()
    assert min_tr_groups.max() <= min_va_groups.min()
    assert min_va_groups.max() <= min_te_groups.min()

    train_val = pd.concat(
        [
            pd.read_parquet(PROCESSED_DATA_DIR / "train.parquet"),
            pd.read_parquet(PROCESSED_DATA_DIR / "val.parquet"),
        ],
        ignore_index=True,
    )
    geo_splits = get_geographic_holdout_splits(train_val, min_district_rows=100)
    assert len(geo_splits) >= 4
    for dist_name, g_in, g_out in geo_splits:
        assert dist_name not in set(g_in["district"])
        assert set(g_out["district"]) == {dist_name}

    assert (DATA_REPORTS_DIR / "split_manifest.json").is_file()
    assert (REPORTS_DIR / "data_split_report.md").is_file()
    manifest = json.loads((DATA_REPORTS_DIR / "split_manifest.json").read_text(encoding="utf-8"))
    assert manifest["zero_group_overlap_verified"] is True
