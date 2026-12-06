"""Centralized project paths, seeds, and Tashkent domain constants."""

from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
INTERIM_DATA_DIR = DATA_DIR / "interim"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
EXTERNAL_DATA_DIR = DATA_DIR / "external"
DATA_REPORTS_DIR = DATA_DIR / "reports"

ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"
MODELS_ARTIFACT_DIR = ARTIFACTS_DIR / "models"
PREPROCESSING_ARTIFACT_DIR = ARTIFACTS_DIR / "preprocessing"
METADATA_ARTIFACT_DIR = ARTIFACTS_DIR / "metadata"

REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
PHASE_REPORTS_DIR = REPORTS_DIR / "phase_reports"
DOCS_DIR = PROJECT_ROOT / "docs"

RANDOM_SEED: int = 42

# Official 12 administrative districts (tumanlar) of Tashkent city
TASHKENT_DISTRICTS: tuple[str, ...] = (
    "Bektemir",
    "Chilonzor",
    "Mirabad",
    "Mirzo Ulugbek",
    "Olmazor",
    "Sergeli",
    "Shayxontohur",
    "Uchtepa",
    "Yakkasaroy",
    "Yangihayot",
    "Yashnobod",
    "Yunusobod",
)

# Bounding box for Tashkent city & immediate metropolitan boundary (sanity validation)
TASHKENT_LAT_BOUNDS: tuple[float, float] = (41.15, 41.45)
TASHKENT_LON_BOUNDS: tuple[float, float] = (69.10, 69.48)
