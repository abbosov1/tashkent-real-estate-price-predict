"""Phase 18 final audit tests: verify documentation suite, notebooks, artifacts, and provenance."""

from __future__ import annotations

import nbformat

from src.config import ARTIFACTS_DIR, DOCS_DIR, PHASE_REPORTS_DIR, PROJECT_ROOT, REPORTS_DIR


def test_complete_documentation_and_notebooks_exist() -> None:
    required_docs = [
        PROJECT_ROOT / "README.md",
        PROJECT_ROOT / "PROJECT_STATUS.md",
        PROJECT_ROOT / "DEVELOPMENT_ROADMAP.md",
        PROJECT_ROOT / "PROJECT_ARCHITECTURE.md",
        PROJECT_ROOT / "CHANGELOG.md",
        DOCS_DIR / "PROJECT_ARCHITECTURE.md",
        DOCS_DIR / "DATA_DICTIONARY.md",
        DOCS_DIR / "DATA_SOURCE_RESEARCH.md",
        DOCS_DIR / "DATA_COLLECTION.md",
        DOCS_DIR / "MODEL_METHODOLOGY.md",
        DOCS_DIR / "MODEL_EVALUATION.md",
        DOCS_DIR / "API_DOCUMENTATION.md",
        DOCS_DIR / "DEPLOYMENT.md",
        DOCS_DIR / "LIMITATIONS.md",
        REPORTS_DIR / "eda_report.md",
        REPORTS_DIR / "model_comparison.md",
        REPORTS_DIR / "hyperparameter_optimization.md",
        REPORTS_DIR / "model_explainability.md",
        REPORTS_DIR / "uncertainty_report.md",
        ARTIFACTS_DIR / "metadata" / "model_metadata.json",
        ARTIFACTS_DIR / "metadata" / "experiment_registry.json",
    ]
    for path in required_docs:
        assert path.is_file(), f"Missing required portfolio deliverable: {path}"
        assert path.stat().st_size > 200, f"Deliverable unexpectedly small: {path}"

    notebooks = [
        "01_exploratory_data_analysis.ipynb",
        "02_feature_engineering.ipynb",
        "03_baseline_models.ipynb",
        "04_advanced_models.ipynb",
        "05_model_evaluation.ipynb",
    ]
    for nb_name in notebooks:
        nb_path = PROJECT_ROOT / "notebooks" / nb_name
        assert nb_path.is_file(), f"Missing notebook: {nb_name}"
        nb = nbformat.read(nb_path, as_version=4)
        code_cells = [c for c in nb.cells if c.cell_type == "code"]
        assert len(code_cells) >= 1
        assert all(c.get("execution_count") is not None for c in code_cells)

    # Verify screenshots exist and are non-trivial rendered PNGs
    for shot in ("01_streamlit_home.png", "02_streamlit_predictor.png"):
        spath = DOCS_DIR / "screenshots" / shot
        assert spath.is_file(), f"Missing screenshot: {spath}"
        assert spath.stat().st_size > 25_000, f"Screenshot looks blank/unrendered: {spath}"

    assert PHASE_REPORTS_DIR.is_dir()


def test_all_19_phase_reports_and_final_project_report_passed() -> None:
    final_rep = PROJECT_ROOT / "FINAL_PROJECT_REPORT.md"
    assert final_rep.is_file()
    assert len(final_rep.read_text(encoding="utf-8")) > 3000

    for phase_idx in range(19):
        fname = f"PHASE_{phase_idx:02d}_REPORT.md"
        rpath = PHASE_REPORTS_DIR / fname
        dpath = DOCS_DIR / "phase_reports" / fname
        assert rpath.is_file(), f"Missing {rpath}"
        assert dpath.is_file(), f"Missing mirrored {dpath}"
        txt = rpath.read_text(encoding="utf-8")
        assert "## 12. Final phase status\nPASSED" in txt, f"Phase {phase_idx} not marked PASSED"

