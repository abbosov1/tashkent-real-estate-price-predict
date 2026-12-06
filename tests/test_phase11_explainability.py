"""Phase 11 tests: verify permutation importance, TreeSHAP explanations, and non-causal framing."""

from __future__ import annotations

import json

from src.config import DATA_REPORTS_DIR, FIGURES_DIR, REPORTS_DIR


def test_explainability_artifacts_and_shap_outputs() -> None:
    sum_path = DATA_REPORTS_DIR / "explainability_summary.json"
    rep_path = REPORTS_DIR / "model_explainability.md"

    assert sum_path.is_file()
    assert rep_path.is_file()
    assert len(list((FIGURES_DIR / "explainability").glob("*.png"))) == 3

    data = json.loads(sum_path.read_text(encoding="utf-8"))
    perm = data["permutation_importance_primary_features"]
    assert len(perm) == 10
    # Area should be among top 2 permutation drivers
    top2 = {perm[0]["feature"], perm[1]["feature"]}
    assert "area" in top2
    assert len(data["global_shap_top15"]) == 15
    assert len(data["sample_individual_explanation"]["top_factors"]) >= 5

    md_text = rep_path.read_text(encoding="utf-8")
    assert "Causation" in md_text and "does not prove causal effect" in md_text
