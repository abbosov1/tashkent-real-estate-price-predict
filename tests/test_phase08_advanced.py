"""Phase 8 tests: verify feature engineering leakage safety and all 4 advanced models."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src.config import DATA_REPORTS_DIR, PROJECT_ROOT, REPORTS_DIR
from src.data.dataset_builder import MODEL_FEATURES
from src.features.engineering import ALL_ENGINEERED_FEATURES, TashkentFeatureEngineer


def test_feature_engineer_handles_missing_coords_via_train_only_centroids() -> None:
    train_df = pd.read_parquet(PROJECT_ROOT / "data" / "processed" / "train.parquet").head(200)
    fe = TashkentFeatureEngineer(include_interactions=True)
    fe.fit(train_df[list(MODEL_FEATURES)])

    sample = train_df[list(MODEL_FEATURES)].iloc[[0]].copy()
    sample["latitude"] = np.nan
    sample["longitude"] = np.nan
    sample["rooms"] = pd.NA
    sample["floor"] = pd.NA
    sample["total_floors"] = pd.NA

    out = fe.transform(sample)
    assert list(out.columns) == list(ALL_ENGINEERED_FEATURES)
    assert bool(out["coord_missing"].iloc[0] == 1.0)
    assert bool(out["rooms_missing"].iloc[0] == 1.0)
    assert not out.isna().any().any()


def test_all_four_advanced_models_trained_and_outperform_baselines() -> None:
    adv_path = DATA_REPORTS_DIR / "advanced_models_results.json"
    base_path = DATA_REPORTS_DIR / "baseline_results.json"
    comp_md = REPORTS_DIR / "model_comparison.md"

    assert adv_path.is_file()
    assert comp_md.is_file()
    assert (PROJECT_ROOT / "notebooks" / "02_feature_engineering.ipynb").is_file()
    assert (PROJECT_ROOT / "notebooks" / "04_advanced_models.ipynb").is_file()

    adv = json.loads(adv_path.read_text(encoding="utf-8"))
    base = json.loads(base_path.read_text(encoding="utf-8"))

    adv_names = {r["model_name"] for r in adv["results"]}
    assert adv_names == {
        "Random Forest Regressor",
        "HistGradientBoosting Regressor",
        "XGBoost Regressor",
        "CatBoost Regressor",
    }

    best_base_mae = min(r["val_metrics"]["mae_usd"] for r in base["results"])
    best_adv_mae = min(r["val_metrics"]["mae_usd"] for r in adv["results"])
    assert best_adv_mae < best_base_mae, f"Expected best GBDT ({best_adv_mae}) < best baseline ({best_base_mae})"
