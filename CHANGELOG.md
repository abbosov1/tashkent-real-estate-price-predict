# Changelog

All notable architectural, data, modeling, API, frontend, and QA changes to **Tashkent Real Estate Price Prediction** are documented in this file.

## [1.1.0] - 2026-12-06
### Added
- Audited `Ayvon.uz` (`/ru/terms/` Section 5 anti-parsing rule -> `REJECTED` in `docs/DATA_SOURCE_RESEARCH.md`) and expanded legally permitted collection across `Tashkent Etagi` (`/realty/` + `/realty_out/`) and `Realt24.uz` to **`3,742` raw / `3,447` valid / `3,133` cleaned Tashkent residential listings** (`2,632` unique property clusters).
- Retrained, re-optimized, and exported `v1.1.0` `CatBoost Regressor`: Validation MAE dropped to **`$14,256`** ($R^2 = 0.7607$, MAPE `9.96%`), and Locked Test (`n=472`) improved to **MedAE `$6,097`**, **MdAPE `7.28%`**, **$R^2 = 0.6329$**, **`76.69%` within `±15%`**, and **`84.11%` within `±20%`**, with tighter conformal intervals (`$21,731` median 80% width).
- Upgraded Streamlit web application with full **3-language localization (`🇺🇿 O'zbekcha`, `🇷🇺 Русский`, `🇬🇧 English`)**, modern PropTech styling, interactive OpenStreetMap Tashkent district & property maps, 1-click scenario presets, and district `$/m²` benchmark deltas (`frontend/streamlit_app/i18n.py`, `app.py`, `styles.py`).

## [1.0.0-phase16-18] - 2026-12-06
### Added
- Completed Phase 16 full-system QA & security audit (`reports/final_qa_report.md`, `50` passing `pytest` tests, `0` `ruff` errors, `0` `mypy` errors across `85` source files).
- Completed Phase 17 production containerization & supervisor startup (`Dockerfile`, `.dockerignore`, `scripts/start_production.sh`, `docs/DEPLOYMENT.md`).
- Completed Phase 18 portfolio documentation (`README.md`, `docs/{DATA_COLLECTION.md,MODEL_METHODOLOGY.md,LIMITATIONS.md}`, `FINAL_PROJECT_REPORT.md`, and all 19 phase reports `PHASE_00_REPORT.md`..`PHASE_18_REPORT.md`).

## [0.16.0-phase15] - 2026-12-06
### Added
- Built 5-page Streamlit product application (`frontend/streamlit_app/app.py`, `api_client.py`, `styles.py`, `data_views.py`), captured live headless Chrome screenshots (`docs/screenshots/`), and verified headless `AppTest` navigation & live FastAPI integration (`tests/test_phase15_frontend.py`).

## [0.15.0-phase14] - 2026-12-06
### Added
- Implemented production-style FastAPI backend in `backend/app/` (`GET /health`, `GET /districts`, `GET /model/info`, `POST /predict`, `POST /predict/batch`), Pydantic v2 strict `extra="forbid"` schemas, restricted CORS, lifespan artifact loading, and sanitized error handlers.
- Added `backend/tests/test_api.py` (4 passing endpoint, batch, missing-artifact, and exception tests).

## [0.14.0-phase13] - 2026-12-06
### Added
- Implemented `src/inference/{validation.py,model_loader.py,output_formatter.py,predictor.py}` and `scripts/run_phase13_export_artifacts.py`.
- Exported versioned `v1.0.0` production artifacts (`champion_model_v1.0.0.joblib`, `uncertainty_calibrator_v1.0.0.joblib`, `feature_engineer_v1.0.0.joblib`, `model_metadata.json`) with pre-deserialization SHA-256 tamper protection.
- Added `tests/test_phase13_inference.py` verifying training-serving parity, key-order invariance, and tamper rejection.

## [0.13.0-phase12] - 2026-12-06
### Added
- Implemented `src/models/uncertainty.py` (`CalibratedUncertaintyPredictor` — locally-adaptive Split Conformal Prediction in log-price space calibrated on `val.parquet` + $k$-NN density & completeness reliability scoring).
- Achieved `82.06%` empirical test coverage at `80%` nominal target (median width `$28,075`) and `90.37%` empirical test coverage at `90%` nominal target (median width `$40,693`) on locked `test.parquet` (`n=301`).
- Generated `reports/uncertainty_report.md` and `tests/test_phase12_uncertainty.py`.

## [0.12.0-phase11] - 2026-12-06
### Added
- Implemented `src/models/explainability.py` and `scripts/run_phase11_explainability.py` computing validation permutation importance, native CatBoost feature importance, exact global TreeSHAP rankings, and single-property local TreeSHAP contributions.
- Generated 3 figures in `reports/figures/explainability/`, `reports/model_explainability.md`, and `tests/test_phase11_explainability.py`.

## [0.11.0-phase10] - 2026-12-06
### Added
- Evaluated tuned `CatBoost Regressor` once on locked `test.parquet` (`n=301`): Test MAE `$20,480.22` (`-22.0%` vs Linear Regression `$26,263.00`, `-6.1%` vs Log-Ridge `$21,801.30`), MedAE `$7,342.58` (`-40.9%` vs Linear), MAPE `13.62%` (vs `21.12%` Linear), MdAPE `8.28%`, `70.43%` within `±15%`, and `79.73%` within `±20%`.
- Conducted district, price-tier, area-band, building-type, temporal (`Realt24`), Leave-One-District-Out, and worst-10 error analyses in `docs/MODEL_EVALUATION.md`, `reports/model_evaluation_report.md`, and executed `notebooks/05_model_evaluation.ipynb`.

## [0.10.0-phase9] - 2026-12-06
### Added
- Implemented `src/models/hpo.py` and `scripts/run_hpo.py` executing 32 deterministic Optuna TPE trials across `CatBoost`, `XGBoost`, and `HistGradientBoosting` using 5-fold `StratifiedGroupKFold` strictly inside `train.parquet` (`test_set_touched = False`).
- Selected `CatBoost Regressor` (`depth=7, l2_leaf_reg=7.29, subsample=0.71, random_strength=2.77`, lowest overfitting gap and `78.33%` validation within `±20%`).
- Generated `reports/hyperparameter_optimization.md`, `data/reports/hpo_trials.csv`, and `tests/test_phase09_hpo.py`.

## [0.9.0-phase8] - 2026-12-06
### Added
- Implemented `src/features/engineering.py` (`TashkentFeatureEngineer` — 27 spatial/structural/interaction features fit strictly on training folds) and `src/models/advanced.py`.
- Trained and compared `CatBoost Regressor` (CV MAE `$18,960`, Val MAE `$21,921`, Val MAPE `14.49%`, Val MdAPE `8.42%`, `68.7%` within `±15%`), `HistGradientBoosting Regressor` (`$22,160`), `XGBoost Regressor` (`$22,736`), and `Random Forest Regressor` (`$23,751`).
- Generated `reports/model_comparison.md`, `notebooks/02_feature_engineering.ipynb`, `notebooks/04_advanced_models.ipynb`, and `tests/test_phase08_advanced.py`.

## [0.8.0-phase7] - 2026-12-06
### Added
- Implemented `src/models/metrics.py`, `src/models/registry.py`, `src/models/baselines.py`, and `scripts/run_baselines.py`.
- Trained and evaluated `Mean Dummy Regressor`, `Median Dummy Regressor`, `Linear Regression` (Val MAE `$28,292`, $R^2=0.3494$), and `Log-Target Ridge Regression` (Val MAE `$25,083`, $R^2=0.4512$, `54.7%` within `±15%`), generating 4 diagnostic plots, `reports/baseline_models_report.md`, and executed `notebooks/03_baseline_models.ipynb`.
- Added `tests/test_phase07_baselines.py`.

## [0.7.0-phase6] - 2026-12-06
### Added
- Implemented `src/data/splitter.py` and `scripts/run_splitter.py` with `StratifiedGroupKFold` (`property_group_id` isolation + `district` balance: `1,394` train / `300` val / `301` locked test), chronological temporal split on timestamped `realt24` subset (`531` rows), and Leave-One-District-Out geographic holdouts.
- Generated `reports/data_split_report.md`, `data/reports/split_manifest.json`, and `tests/test_phase06_splitter.py`.

## [0.6.0-phase5] - 2026-12-06
### Added
- Implemented `src/data/dataset_builder.py`, `scripts/run_dataset_builder.py`, `docs/DATA_DICTIONARY.md`, `reports/leakage_audit_report.md`, and `data/processed/modeling_dataset.parquet` (`v1.0.0`, `SHA-256: 8b753bf70ac2...`).
- Verified formal zero-leakage audit (`tests/test_phase05_dataset.py`).

## [0.5.0-phase4] - 2026-12-06
### Added
- Implemented `src/data/eda.py` and `scripts/build_eda_notebook.py`; generated 10 publication-grade charts in `reports/figures/eda/`, `data/reports/eda_summary.json`, `reports/eda_report.md`, and executed `notebooks/01_exploratory_data_analysis.ipynb`.
- Added `tests/test_phase04_eda.py`.
### Fixed
- Fixed substring order in `src/data_collection/normalizer.py` (`normalize_property_type`) so Etagi `newhousesflats` new-build apartments map to `Apartment` (`1,929` apartments, `61` houses, `5` townhouses) rather than `House`.

## [0.4.0-phase3] - 2026-12-06
### Added
- Implemented `src/data/cleaner.py` and `scripts/run_cleaning.py` with multi-stage spatial/field deduplication, Union-Find `property_group_id` clustering for relisted properties, CBU currency verification, domain validation, source-stratified missingness audit, and luxury-preserving outlier diagnostics.
- Cleaned dataset (`data/interim/cleaned_listings.parquet`): `1,995` validated Tashkent listings across `1,765` unique property clusters (`161` duplicates + `4` price/rate data errors removed and archived in `cleaning_rejected_listings.parquet`).
- Generated `reports/data_quality_report.md`, `data/reports/data_quality_audit.json`, and `tests/test_phase03_cleaning.py`.

## [0.3.0-phase2] - 2026-12-06
### Added
- Implemented modular, resumable, rate-limited data collection pipeline in `src/data_collection/` (`base_collector.py`, `fx_rates.py`, `source_realt24.py`, `source_etagi.py`, `parser.py`, `normalizer.py`, `validators.py`, `deduplicator.py`, `pipeline.py`) and CLI `scripts/run_collection.py`.
- Collected 2,274 raw residential listings from approved Tashkent sources (`Realt24.uz` and `Tashkent Etagi`) with in-memory PII stripping and official CBU USD/UZS rate (`12,084.47` UZS/USD, `05.12.2026`), yielding 2,160 schema-validated Tashkent listings across all 12 districts.
- Added `tests/test_phase02_collection.py` (8 passing tests).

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
