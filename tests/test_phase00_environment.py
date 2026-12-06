"""Phase 0 tests: verify workspace structure, governance docs, and environment."""

from __future__ import annotations

import importlib
import sys

from src.config import (
    ARTIFACTS_DIR,
    DATA_DIR,
    DOCS_DIR,
    PHASE_REPORTS_DIR,
    PROJECT_ROOT,
    RANDOM_SEED,
    REPORTS_DIR,
    TASHKENT_DISTRICTS,
)


def test_python_version_supported() -> None:
    assert sys.version_info >= (3, 11), f"Expected Python >= 3.11, got {sys.version}"


def test_required_directories_exist() -> None:
    expected_dirs = [
        DATA_DIR / "raw",
        DATA_DIR / "interim",
        DATA_DIR / "processed",
        DATA_DIR / "external",
        DATA_DIR / "reports",
        PROJECT_ROOT / "notebooks",
        PROJECT_ROOT / "src" / "data_collection",
        PROJECT_ROOT / "src" / "data",
        PROJECT_ROOT / "src" / "features",
        PROJECT_ROOT / "src" / "models",
        PROJECT_ROOT / "src" / "inference",
        PROJECT_ROOT / "backend" / "app",
        PROJECT_ROOT / "backend" / "tests",
        PROJECT_ROOT / "frontend" / "streamlit_app",
        ARTIFACTS_DIR / "models",
        ARTIFACTS_DIR / "preprocessing",
        ARTIFACTS_DIR / "metadata",
        REPORTS_DIR,
        PHASE_REPORTS_DIR,
        DOCS_DIR,
        DOCS_DIR / "phase_reports",
        PROJECT_ROOT / "tests",
        PROJECT_ROOT / "scripts",
    ]
    for directory in expected_dirs:
        assert directory.is_dir(), f"Missing required directory: {directory}"


def test_phase0_governance_documents_exist() -> None:
    expected_files = [
        PROJECT_ROOT / "PROJECT_STATUS.md",
        PROJECT_ROOT / "DEVELOPMENT_ROADMAP.md",
        PROJECT_ROOT / "PROJECT_ARCHITECTURE.md",
        DOCS_DIR / "PROJECT_ARCHITECTURE.md",
        PROJECT_ROOT / "CHANGELOG.md",
        PROJECT_ROOT / "pyproject.toml",
        PROJECT_ROOT / "requirements.txt",
        PROJECT_ROOT / ".gitignore",
        PROJECT_ROOT / ".env.example",
    ]
    for filepath in expected_files:
        assert filepath.is_file(), f"Missing required file: {filepath}"
        assert filepath.stat().st_size > 50, f"File unexpectedly empty: {filepath}"


def test_roadmap_contains_all_19_phases() -> None:
    roadmap_text = (PROJECT_ROOT / "DEVELOPMENT_ROADMAP.md").read_text(encoding="utf-8")
    for phase_num in range(19):
        assert f"## Phase {phase_num}:" in roadmap_text, f"Phase {phase_num} missing from roadmap"


def test_tashkent_districts_canonical_list() -> None:
    assert len(TASHKENT_DISTRICTS) == 12
    assert "Chilonzor" in TASHKENT_DISTRICTS
    assert "Yunusobod" in TASHKENT_DISTRICTS
    assert RANDOM_SEED == 42


def test_core_ml_and_web_dependencies_importable() -> None:
    required_modules = [
        "requests",
        "bs4",
        "pandas",
        "numpy",
        "pyarrow",
        "sklearn",
        "catboost",
        "xgboost",
        "optuna",
        "shap",
        "matplotlib",
        "seaborn",
        "plotly",
        "fastapi",
        "pydantic",
        "uvicorn",
        "streamlit",
        "httpx",
    ]
    for mod in required_modules:
        imported = importlib.import_module(mod)
        assert imported is not None
