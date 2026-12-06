"""Phase 10 tests: verify locked test evaluation, subgroup breakdown, and baseline comparison."""

from __future__ import annotations

import json

from src.config import DATA_REPORTS_DIR, DOCS_DIR, FIGURES_DIR, PROJECT_ROOT, REPORTS_DIR


def test_final_test_evaluation_complete_and_beats_baselines() -> None:
    ev_path = DATA_REPORTS_DIR / "final_test_evaluation.json"
    rep_path = REPORTS_DIR / "model_evaluation_report.md"
    doc_path = DOCS_DIR / "MODEL_EVALUATION.md"
    nb_path = PROJECT_ROOT / "notebooks" / "05_model_evaluation.ipynb"

    assert ev_path.is_file()
    assert rep_path.is_file()
    assert doc_path.is_file()
    assert nb_path.is_file()
    assert len(list((FIGURES_DIR / "evaluation").glob("*.png"))) == 2

    ev = json.loads(ev_path.read_text(encoding="utf-8"))
    tm = ev["test_metrics"]
    base_maes = [b["test_metrics"]["mae_usd"] for b in ev["baseline_test_comparison"]]
    assert tm["mae_usd"] < min(base_maes)
    assert len(ev["by_district"]) == 12
    assert len(ev["by_price_segment"]) == 4
    assert len(ev["by_area_segment"]) == 4
    assert len(ev["worst_10_errors"]) == 10
