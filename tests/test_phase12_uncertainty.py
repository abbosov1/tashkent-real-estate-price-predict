"""Phase 12 tests: verify calibrated conformal intervals and honest reliability assessment."""

from __future__ import annotations

import json

from src.config import DATA_REPORTS_DIR, FIGURES_DIR, REPORTS_DIR


def test_conformal_uncertainty_coverage_and_subgroup_metrics() -> None:
    sum_path = DATA_REPORTS_DIR / "uncertainty_summary.json"
    rep_path = REPORTS_DIR / "uncertainty_report.md"
    fig_path = FIGURES_DIR / "uncertainty" / "01_conformal_prediction_intervals.png"

    assert sum_path.is_file()
    assert rep_path.is_file()
    assert fig_path.is_file()

    data = json.loads(sum_path.read_text(encoding="utf-8"))
    cov80 = data["test_marginal_coverage_80_pct"]
    cov90 = data["test_marginal_coverage_90_pct"]

    # Finite-sample conformal calibration on n=300 val evaluated on n=301 test should track nominal levels closely
    assert 72.0 <= cov80 <= 92.0, f"Unexpected 80% coverage: {cov80}"
    assert 82.0 <= cov90 <= 98.0, f"Unexpected 90% coverage: {cov90}"
    assert cov90 >= cov80
    assert data["mean_width_90_usd"] > data["mean_width_80_usd"] > 0
    assert len(data["coverage_by_district"]) == 12
    assert len(data["coverage_by_price_segment"]) == 4

    md = rep_path.read_text(encoding="utf-8")
    assert "not constitute a formal bank, tax, or legal property appraisal" in md
