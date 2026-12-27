"""Phase 6 Leakage-Safe Train / Validation / Test Splitting Strategies."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from src.config import DATA_REPORTS_DIR, PROCESSED_DATA_DIR, RANDOM_SEED, REPORTS_DIR
from src.data.dataset_builder import MODEL_FEATURES, TARGET_COLUMN


def _sha256_bytes(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def create_group_stratified_splits(
    df: pd.DataFrame,
    seed: int = RANDOM_SEED,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Create ~70% Train / ~15% Validation / ~15% Locked Test splits using StratifiedGroupKFold
    grouped by `property_group_id` and stratified by `district`.
    Guarantees zero `property_group_id` overlap across partitions while preserving district balance.
    """
    work = df.reset_index(drop=True).copy()
    groups = work["property_group_id"].astype(str).to_numpy()
    strata = work["district"].astype(str).to_numpy()

    # Use 20 stratified group folds (~5% each): 3 folds (15%) -> test, 3 folds (15%) -> val, 14 folds (70%) -> train
    sgkf = StratifiedGroupKFold(n_splits=20, shuffle=True, random_state=seed)
    fold_assignment = np.full(len(work), -1, dtype=int)
    for fold_idx, (_, val_idx) in enumerate(sgkf.split(work, strata, groups)):
        fold_assignment[val_idx] = fold_idx

    test_mask = np.isin(fold_assignment, [0, 1, 2])
    val_mask = np.isin(fold_assignment, [3, 4, 5])
    train_mask = ~(test_mask | val_mask)

    train_df = work[train_mask].reset_index(drop=True)
    val_df = work[val_mask].reset_index(drop=True)
    test_df = work[test_mask].reset_index(drop=True)

    # Hard assertion: zero group leakage
    g_train = set(train_df["property_group_id"])
    g_val = set(val_df["property_group_id"])
    g_test = set(test_df["property_group_id"])
    assert not (g_train & g_val), "Group leakage between train and val!"
    assert not (g_train & g_test), "Group leakage between train and test!"
    assert not (g_val & g_test), "Group leakage between val and test!"

    return train_df, val_df, test_df


def create_temporal_split(
    df: pd.DataFrame,
    train_frac: float = 0.70,
    val_frac: float = 0.15,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split by both group and strict UTC time; purge groups spanning cutoffs.

    Each retained group is wholly in one partition. Records with unknown time
    cannot establish chronology, and crossing groups are excluded instead of
    leaking future relistings into training or older rows into validation.
    """
    if not (0 < train_frac < 1 and 0 < val_frac < 1 and train_frac + val_frac < 1):
        raise ValueError("train_frac and val_frac must be positive and sum to less than one")
    ts_df = df[df["published_at"].notna() & df["property_group_id"].notna()].copy()
    ts_df["_pub_dt"] = pd.to_datetime(ts_df["published_at"], utc=True, errors="coerce")
    ts_df = ts_df[ts_df["_pub_dt"].notna()].reset_index(drop=True)
    bounds = ts_df.groupby("property_group_id")["_pub_dt"].agg(["min", "max"])
    starts = bounds["min"].sort_values()
    n_g = len(starts)
    n_train = int(round(n_g * train_frac))
    n_val = int(round(n_g * val_frac))
    if min(n_train, n_val, n_g - n_train - n_val) < 1:
        raise ValueError("Too few timestamped property groups for three partitions")
    cutoff_val, cutoff_test = starts.iloc[n_train], starts.iloc[n_train + n_val]
    if cutoff_val >= cutoff_test:
        raise ValueError("Not enough distinct publication times for strict partitions")
    train_groups = bounds.index[bounds["max"] < cutoff_val]
    val_groups = bounds.index[(bounds["min"] >= cutoff_val) & (bounds["max"] < cutoff_test)]
    test_groups = bounds.index[bounds["min"] >= cutoff_test]

    parts = tuple(
        ts_df[ts_df["property_group_id"].isin(group_ids)]
        .sort_values("_pub_dt", kind="stable").reset_index(drop=True)
        for group_ids in (train_groups, val_groups, test_groups)
    )
    if any(part.empty for part in parts):
        raise ValueError("Strict time/group split has an empty partition; collect more dated groups")
    if not (parts[0]["_pub_dt"].max() < parts[1]["_pub_dt"].min()
            and parts[1]["_pub_dt"].max() < parts[2]["_pub_dt"].min()):
        raise RuntimeError("Temporal partition leakage")
    return (parts[0].drop(columns=["_pub_dt"]), parts[1].drop(columns=["_pub_dt"]),
            parts[2].drop(columns=["_pub_dt"]))


def get_group_cv_splits(
    train_df: pd.DataFrame,
    n_splits: int = 5,
    seed: int = RANDOM_SEED,
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Generate group-aware cross-validation index pairs strictly inside the training/tuning set."""
    sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    X_dummy = train_df[list(MODEL_FEATURES)]
    y_strata = train_df["district"].astype(str)
    groups = train_df["property_group_id"].astype(str)
    return [(tr_idx, va_idx) for tr_idx, va_idx in sgkf.split(X_dummy, y_strata, groups)]


def get_geographic_holdout_splits(
    train_val_df: pd.DataFrame,
    min_district_rows: int = 100,
) -> list[tuple[str, pd.DataFrame, pd.DataFrame]]:
    """
    Generate Leave-One-District-Out (LODO) splits for districts with sufficient sample size
    to test spatial coordinate generalization on unseen administrative districts.
    """
    counts = train_val_df["district"].value_counts()
    eligible = sorted(counts[counts >= min_district_rows].index.tolist())
    splits: list[tuple[str, pd.DataFrame, pd.DataFrame]] = []
    for dist in eligible:
        holdout_mask = train_val_df["district"] == dist
        holdout_groups = set(train_val_df.loc[holdout_mask, "property_group_id"])
        in_mask = ~train_val_df["property_group_id"].isin(holdout_groups)
        splits.append(
            (
                dist,
                train_val_df[in_mask].reset_index(drop=True),
                train_val_df[holdout_mask].reset_index(drop=True),
            )
        )
    return splits


def build_and_save_splits(
    modeling_parquet: Path = PROCESSED_DATA_DIR / "modeling_dataset.parquet",
    out_dir: Path = PROCESSED_DATA_DIR,
    manifest_path: Path = DATA_REPORTS_DIR / "split_manifest.json",
    report_md_path: Path = REPORTS_DIR / "data_split_report.md",
    seed: int = RANDOM_SEED,
) -> dict[str, Any]:
    """Execute and persist primary group-aware splits, temporal splits, and split audit report."""
    out_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(modeling_parquet)

    train_df, val_df, test_df = create_group_stratified_splits(df, seed=seed)
    t_train, t_val, t_test = create_temporal_split(df)
    geo_splits = get_geographic_holdout_splits(pd.concat([train_df, val_df], ignore_index=True))

    train_path = out_dir / "train.parquet"
    val_path = out_dir / "val.parquet"
    test_path = out_dir / "test.parquet"

    t_train_path = out_dir / "temporal_train.parquet"
    t_val_path = out_dir / "temporal_val.parquet"
    t_test_path = out_dir / "temporal_test.parquet"

    train_df.to_parquet(train_path, index=False)
    val_df.to_parquet(val_path, index=False)
    test_df.to_parquet(test_path, index=False)

    t_train.to_parquet(t_train_path, index=False)
    t_val.to_parquet(t_val_path, index=False)
    t_test.to_parquet(t_test_path, index=False)

    def _part_stats(pdf: pd.DataFrame) -> dict[str, Any]:
        return {
            "rows": len(pdf),
            "pct_of_total": round(len(pdf) / max(len(df), 1) * 100.0, 2),
            "unique_groups": int(pdf["property_group_id"].nunique()),
            "districts_covered": int(pdf["district"].nunique()),
            "median_price_usd": round(float(pdf[TARGET_COLUMN].median()), 2) if len(pdf) else None,
            "mean_price_usd": round(float(pdf[TARGET_COLUMN].mean()), 2) if len(pdf) else None,
        }

    dated_rows = int((pd.to_datetime(df["published_at"], utc=True, errors="coerce").notna() & df["property_group_id"].notna()).sum())
    temporal_retained = len(t_train) + len(t_val) + len(t_test)
    manifest: dict[str, Any] = {
        "created_at": datetime.now(UTC).isoformat(),
        "random_seed": seed,
        "primary_strategy": "StratifiedGroupKFold (20 folds: 14 train / 3 val / 3 locked test) grouped on property_group_id, stratified on district",
        "zero_group_overlap_verified": True,
        "partitions": {
            "train": {**_part_stats(train_df), "sha256": _sha256_bytes(train_path)},
            "val": {**_part_stats(val_df), "sha256": _sha256_bytes(val_path)},
            "test": {**_part_stats(test_df), "sha256": _sha256_bytes(test_path)},
        },
        "temporal_subset_evaluation": {
            "description": "Chronological split on Realt24 subset carrying verified ISO-8601 published_at timestamps",
            "total_timestamped_rows": dated_rows,
            "retained_rows": temporal_retained,
            "purged_cross_cutoff_rows": dated_rows - temporal_retained,
            "strict_chronology_verified": True,
            "train_min_published_at": str(t_train["published_at"].min()),
            "val_min_published_at": str(t_val["published_at"].min()),
            "test_min_published_at": str(t_test["published_at"].min()),
            "train_rows": len(t_train),
            "val_rows": len(t_val),
            "test_rows": len(t_test),
            "train_max_published_at": str(t_train["published_at"].max()) if len(t_train) else None,
            "val_max_published_at": str(t_val["published_at"].max()) if len(t_val) else None,
            "test_max_published_at": str(t_test["published_at"].max()) if len(t_test) else None,
        },
        "geographic_holdout_districts": [
            {"district": d, "train_rows": len(tr), "holdout_rows": len(ho)}
            for d, tr, ho in geo_splits
        ],
    }

    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    # District distribution table across splits
    dist_df = pd.DataFrame(
        {
            "Train": train_df["district"].value_counts(),
            "Validation": val_df["district"].value_counts(),
            "Locked Test": test_df["district"].value_counts(),
        }
    ).fillna(0).astype(int)
    dist_rows_md = "\n".join(
        f"| {idx} | {row['Train']} | {row['Validation']} | {row['Locked Test']} |"
        for idx, row in dist_df.iterrows()
    )

    geo_rows_md = "\n".join(
        f"| {item['district']} | {item['train_rows']} | {item['holdout_rows']} |"
        for item in manifest["geographic_holdout_districts"]
    )

    p_tr = manifest["partitions"]["train"]
    p_va = manifest["partitions"]["val"]
    p_te = manifest["partitions"]["test"]
    ts_info = manifest["temporal_subset_evaluation"]

    report_md = f"""# Data Splitting & Final Test Protection Report

- **Generated At**: `{manifest['created_at']}`
- **Deterministic Random Seed**: `{seed}`
- **Zero Duplicate-Group Leakage Verified**: `{manifest['zero_group_overlap_verified']}`

## 1. Primary Evaluation Split (Group-Aware + District-Stratified)

Real estate portals contain relisted and multi-agency near-duplicate apartments. Using naive `train_test_split` would place near-identical units into both training and test sets, artificially inflating $R^2$ and deflating MAE. We therefore partition using `StratifiedGroupKFold` (`groups=property_group_id`, `y=district`):

| Partition | Rows | Share | Unique Property Clusters | Districts Present | Median Price (USD) | Mean Price (USD) | SHA-256 |
|---|---:|---:|---:|---:|---:|---:|---|
| **Train** | {p_tr['rows']} | {p_tr['pct_of_total']}% | {p_tr['unique_groups']} | {p_tr['districts_covered']} | ${p_tr['median_price_usd']:,.0f} | ${p_tr['mean_price_usd']:,.0f} | `{p_tr['sha256'][:12]}...` |
| **Validation** | {p_va['rows']} | {p_va['pct_of_total']}% | {p_va['unique_groups']} | {p_va['districts_covered']} | ${p_va['median_price_usd']:,.0f} | ${p_va['mean_price_usd']:,.0f} | `{p_va['sha256'][:12]}...` |
| **Locked Test** | {p_te['rows']} | {p_te['pct_of_total']}% | {p_te['unique_groups']} | {p_te['districts_covered']} | ${p_te['median_price_usd']:,.0f} | ${p_te['mean_price_usd']:,.0f} | `{p_te['sha256'][:12]}...` |

### District Balance Across Primary Splits

| District | Train | Validation | Locked Test |
|---|---:|---:|---:|
{dist_rows_md}

---

## 2. Temporal Split Strategy (`Realt24` Timestamped Subset)
- Because `Tashkent Etagi` catalog pages do not expose publication timestamps (`published_at = null`), whereas `Realt24.uz` provides exact UTC `publishedAt` timestamps (`n = {ts_info['total_timestamped_rows']}`), we persist a dedicated chronological split (`temporal_train.parquet`: `{ts_info['train_rows']}`, `temporal_val.parquet`: `{ts_info['val_rows']}`, `temporal_test.parquet`: `{ts_info['test_rows']}`) with strictly separated UTC time ranges and no group overlap. {ts_info['purged_cross_cutoff_rows']} rows belonging to cutoff-spanning groups are excluded; no timestamps are fabricated for Etagi records.

---

## 3. Geographic Generalization Holdout (`Leave-One-District-Out`)
To test how spatial coordinate features (`latitude`, `longitude`, radial distance to center) generalize to unseen administrative districts where sample sizes (`>= 100` rows in Train+Val) permit meaningful evaluation:

| Held-Out District | In-Sample Train Rows | Held-Out District Rows |
|---|---:|---:|
{geo_rows_md}

> *Limitation Note*: Peripheral districts with `< 50` total listings (`Yangihayot`, `Olmazor`, `Uchtepa`) are too small for standalone district-holdout claims and are evaluated via subgroup error analysis instead.

---

## 4. Final Test Set Protection Protocol
- `data/processed/test.parquet` is **strictly locked** during Phase 7 (Baselines), Phase 8 (Advanced Models), and Phase 9 (Hyperparameter Optimization).
- All model selection, feature engineering decisions, and Optuna/CV tuning use `train.parquet`, 5-fold `StratifiedGroupKFold` CV inside `train.parquet`, and `val.parquet`.
- `test.parquet` is evaluated in Phase 10 for unbiased generalization reporting.
"""
    report_md_path.parent.mkdir(parents=True, exist_ok=True)
    report_md_path.write_text(report_md, encoding="utf-8")
    return manifest
