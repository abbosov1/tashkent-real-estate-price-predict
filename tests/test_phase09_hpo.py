"""Phase 9 tests: verify HPO trial logging, reproducibility, and untouched test set."""

from __future__ import annotations

import json

import pandas as pd

from src.config import DATA_REPORTS_DIR, FIGURES_DIR, METADATA_ARTIFACT_DIR, REPORTS_DIR


def test_hpo_artifacts_and_test_set_protection() -> None:
    summary_path = DATA_REPORTS_DIR / "hpo_summary.json"
    trials_path = DATA_REPORTS_DIR / "hpo_trials.csv"
    report_path = REPORTS_DIR / "hyperparameter_optimization.md"
    fig_path = FIGURES_DIR / "hpo" / "01_hpo_trials_and_overfitting.png"
    reg_path = METADATA_ARTIFACT_DIR / "experiment_registry.json"

    assert summary_path.is_file()
    assert trials_path.is_file()
    assert report_path.is_file()
    assert fig_path.is_file()

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["test_set_touched"] is False
    assert summary["total_trials_executed"] >= 30
    assert summary["selected_champion_family"] in {
        "CatBoost Regressor",
        "XGBoost Regressor",
        "HistGradientBoosting Regressor",
    }

    trials_df = pd.read_csv(trials_path)
    assert len(trials_df) == summary["total_trials_executed"]
    assert {"model_family", "trial_number", "cv_mae_usd", "overfit_gap_usd"}.issubset(trials_df.columns)

    # Confirm no experiment in registry through Phase 9 populated test_metrics
    registry = json.loads(reg_path.read_text(encoding="utf-8"))
    pre_phase10 = [r for r in registry if r["phase"].startswith(("Phase 7", "Phase 8", "Phase 9"))]
    assert len(pre_phase10) >= 10
    for rec in pre_phase10:
        assert rec["test_metrics"] is None, f"Premature test evaluation detected in {rec['experiment_id']}"
