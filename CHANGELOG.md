# Changelog

All notable architectural, data, modeling, API, frontend, and QA changes to **Tashkent Real Estate Price Prediction** are documented in this file.

## [0.2.0-phase1] - 2026-12-06
### Added
- Completed empirical legal and technical audit of 10 candidate data & FX sources in `docs/DATA_SOURCE_RESEARCH.md`.
- Rejected OLX.uz (CloudFront 403), Uybor.uz (Rules Clause 1.4.1/3.2), Urbo.uz (`robots.txt` AI/parsing ban), Uysot.uz (HTTP 429 gate), Domtut.uz, and Immo.uz; marked Joymee.uz `NEEDS_AUTHORIZATION` (User Agreement Clause 14.1.з).
- Approved `Realt24.uz` and `Tashkent Etagi` (explicit `robots.txt` permissions + explicit reproduction-with-link licensing) and `CBU.uz` official USD/UZS JSON API.
- Added `tests/test_phase01_data_sources.py`.

## [0.1.0-phase0] - 2026-12-06
### Added
- Initialized Git repository (`main` branch) and audited Linux development environment.
- Created isolated CPython 3.12.3 virtual environment (`.venv`) and dependency manifests (`pyproject.toml`, `requirements.txt`).
- Established full modular directory layout (`data/`, `notebooks/`, `src/`, `backend/`, `frontend/`, `artifacts/`, `reports/`, `docs/`, `tests/`, `scripts/`).
- Added initial governance and architecture artifacts (`PROJECT_ARCHITECTURE.md`, `DEVELOPMENT_ROADMAP.md`, `PROJECT_STATUS.md`, `.gitignore`, `.env.example`).
