"""Phase 7 tests: verify Scikit-learn baseline pipelines, zero leakage, and reproducibility."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src.config import (
    DATA_REPORTS_DIR,
    FIGURES_DIR,
    METADATA_ARTIFACT_DIR,
    PROCESSED_DATA_DIR,
    REPORTS_DIR,
)
from src.data.dataset_builder import MODEL_FEATURES, NUMERIC_FEATURES, TARGET_COLUMN
from src.models.baselines import build_baseline_pipelines


def test_baseline_pipelines_fit_on_train_only_and_are_deterministic() -> None:
    train_df = pd.read_parquet(PROCESSED_DATA_DIR / "train.parquet").head(250)
    val_df = pd.read_parquet(PROCESSED_DATA_DIR / "val.parquet").head(60)

    X_tr = train_df[list(MODEL_FEATURES)].copy()
    X_va = val_df[list(MODEL_FEATURES)].copy()
    for c in NUMERIC_FEATURES:
        X_tr[c] = pd.to_numeric(X_tr[c], errors="coerce").astype("float64")
        X_va[c] = pd.to_numeric(X_va[c], errors="coerce").astype("float64")
    y_tr = train_df[TARGET_COLUMN].to_numpy(dtype=float)

    pipes1 = build_baseline_pipelines()
    pipes2 = build_baseline_pipelines()
    for name in ("Mean Dummy Regressor", "Median Dummy Regressor", "Linear Regression", "Log-Target Ridge Regression"):
        pipes1[name].fit(X_tr, y_tr)
        pipes2[name].fit(X_tr, y_tr)
        p1 = pipes1[name].predict(X_va)
        p2 = pipes2[name].predict(X_va)
        assert np.allclose(p1, p2), f"Non-deterministic predictions for {name}"

    # Verify imputer statistics match X_tr, NOT X_tr + X_va
    num_imputer = pipes1["Linear Regression"].named_steps["preprocess"].named_transformers_["num"].named_steps["imputer"]
    assert np.isclose(num_imputer.statistics_[0], float(X_tr["area"].median()))


def test_baseline_artifacts_and_linear_beats_dummy() -> None:
    res_path = DATA_REPORTS_DIR / "baseline_results.json"
    rep_path = REPORTS_DIR / "baseline_models_report.md"
    reg_path = METADATA_ARTIFACT_DIR / "experiment_registry.json"

    assert res_path.is_file()
    assert rep_path.is_file()
    assert reg_path.is_file()
    assert len(list((FIGURES_DIR / "baselines").glob("*.png"))) == 4

    data = json.loads(res_path.read_text(encoding="utf-8"))
    by_name = {r["model_name"]: r["val_metrics"] for r in data["results"]}
    assert by_name["Linear Regression"]["mae_usd"] < by_name["Median Dummy Regressor"]["mae_usd"]
    assert by_name["Linear Regression"]["r2"] > by_name["Mean Dummy Regressor"]["r2"] + 0.25
    assert by_name["Log-Target Ridge Regression"]["mae_usd"] < by_name["Median Dummy Regressor"]["mae_usd"]
