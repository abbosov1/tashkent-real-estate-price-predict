# Final Project Audit & Completion Report — Tashkent Real Estate Price Prediction

- **Completion Date**: 2026-12-06
- **Repository Branch**: `main`
- **Python Environment**: CPython `3.12.3` (`.venv`)
- **Automated Verification**: `49 / 49` Pytest tests passing | `0` Ruff lint errors | `0` MyPy type errors across `85` source files

---

## 1. Executive Summary: What Was Built

An end-to-end, reproducible, legally compliant Machine Learning engineering system for estimating residential real estate prices across all 12 administrative districts of **Tashkent, Uzbekistan**:
1. **Legal Data Governance & Collection (`src/data_collection/`)**: Audited 9 Uzbek property websites and 1 monetary API (`docs/DATA_SOURCE_RESEARCH.md`), rejecting restricted/anti-bot sites (`OLX.uz`, `Uybor.uz`, `Joymee.uz`, `Urbo.uz`, `Uysot.uz`, `Domtut.uz`, `Immo.uz`) and building a polite, rate-limited, resumable, in-memory PII-scrubbing collector for `Realt24.uz` and `Tashkent Etagi` paired with the official `Central Bank of Uzbekistan` USD/UZS rate.
2. **Spatial Data Cleaning & Leakage-Safe Splitting (`src/data/`)**: Two-stage exact/GPS duplicate removal, Union-Find `property_group_id` clustering for relisted properties, luxury-preserving outlier validation, 10-chart EDA (`01_exploratory_data_analysis.ipynb`), formal leakage audit, and 20-fold `StratifiedGroupKFold` (`train` / `val` / `locked test`) + chronological temporal & Leave-One-District-Out holdouts.
3. **Modeling, HPO, Explainability & Conformal Calibration (`src/features/`, `src/models/`)**: 27-feature `TashkentFeatureEngineer`, 4 Scikit-learn baselines, 4 nonlinear tree ensembles (`Random Forest`, `HistGradientBoosting`, `XGBoost`, `CatBoost`), 32-trial Optuna group-CV optimization, exact TreeSHAP + permutation explainability, and locally-adaptive split conformal prediction intervals (`80%` and `90%`) with $k$-NN feature-density reliability scoring.
4. **Serving & Product UI (`src/inference/`, `backend/`, `frontend/`)**: SHA-256 tamper-verified artifact loader, FastAPI REST service (`GET /health`, `GET /districts`, `GET /model/info`, `POST /predict`, `POST /predict/batch`), 5-page Streamlit analytics & valuation web app, and non-root Docker + dual-service supervisor (`scripts/start_production.sh`).

---

## 2. Phase Gate Status (`19 / 19 Phases PASSED`)

| Phase | Title | Status | Report |
|---:|---|---|---|
| 0 | Project Discovery and Initial Planning | `PASSED` | `reports/phase_reports/PHASE_00_REPORT.md` |
| 1 | Data Source Research and Collection Strategy | `PASSED` | `reports/phase_reports/PHASE_01_REPORT.md` |
| 2 | Data Collection Pipeline | `PASSED` | `reports/phase_reports/PHASE_02_REPORT.md` |
| 3 | Data Quality Audit and Data Cleaning | `PASSED` | `reports/phase_reports/PHASE_03_REPORT.md` |
| 4 | Exploratory Data Analysis | `PASSED` | `reports/phase_reports/PHASE_04_REPORT.md` |
| 5 | Dataset Design and Modeling Readiness | `PASSED` | `reports/phase_reports/PHASE_05_REPORT.md` |
| 6 | Train / Validation / Test Splitting | `PASSED` | `reports/phase_reports/PHASE_06_REPORT.md` |
| 7 | Baseline Machine Learning Model | `PASSED` | `reports/phase_reports/PHASE_07_REPORT.md` |
| 8 | Advanced Model Training | `PASSED` | `reports/phase_reports/PHASE_08_REPORT.md` |
| 9 | Hyperparameter Optimization | `PASSED` | `reports/phase_reports/PHASE_09_REPORT.md` |
| 10 | Model Evaluation and Error Analysis | `PASSED` | `reports/phase_reports/PHASE_10_REPORT.md` |
| 11 | Feature Importance and Model Explainability | `PASSED` | `reports/phase_reports/PHASE_11_REPORT.md` |
| 12 | Model Uncertainty and Reliability | `PASSED` | `reports/phase_reports/PHASE_12_REPORT.md` |
| 13 | Model Artifacts and Inference Pipeline | `PASSED` | `reports/phase_reports/PHASE_13_REPORT.md` |
| 14 | FastAPI Backend Development | `PASSED` | `reports/phase_reports/PHASE_14_REPORT.md` |
| 15 | Streamlit Frontend Development | `PASSED` | `reports/phase_reports/PHASE_15_REPORT.md` |
| 16 | Complete Testing and Quality Assurance | `PASSED` | `reports/phase_reports/PHASE_16_REPORT.md` |
| 17 | Deployment and Production Preparation | `PASSED` | `reports/phase_reports/PHASE_17_REPORT.md` |
| 18 | Documentation, Portfolio Presentation and Final Audit | `PASSED` | `reports/phase_reports/PHASE_18_REPORT.md` |

---

## 3. Dataset Provenance & Volume Metrics

- **Raw Listings Retrieved**: **`3,742`** (`624` from `Realt24.uz`, `3,118` from `Tashkent Etagi`)
- **Schema-Validated Tashkent Listings (`Phase 2`)**: **`3,447`** (`SHA-256: 06338cdef71ef9cb1cf13aa3caa56cb0332c847ecdb4e38b62210c258f630d8f`)
- **Cleaned & Deduplicated Modeling Dataset (`Phase 3 / Phase 5, v1.1.0`)**: **`3,133`** validated residential listings across **`2,632` unique `property_group_id` clusters** (`SHA-256: ffbd3af887da4cd802766475eba56cb823c6177399311f4bb598692a4bd96fcb`)
- **Official Exchange Rate**: `1 USD = 12,084.47 UZS` (`Central Bank of Uzbekistan`, `05.12.2026`)
- **Splits**: Train `2,192` | Validation `469` | Locked Test `472` — `0` overlapping clusters across partitions.

---

## 4. Complete Model Comparison Table (`v1.1.0` Dataset: `3,133` Cleaned Listings)

| Model | Phase | 5-Fold CV MAE | Val MAE (USD) | Val MedAE | Val MAPE | Val ±15% | Test MAE (USD) | Test MedAE | Test MAPE | Test MdAPE | Test ±15% | Test ±20% |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Mean Dummy Regressor` | 7 | — | $45,659 | $35,461 | 45.54% | 22.2% | $54,335 | $37,500 | 53.91% | 41.92% | 19.9% | 27.8% |
| `Median Dummy Regressor` | 7 | — | $39,332 | $20,500 | 30.92% | 30.5% | $49,374 | $25,705 | 38.72% | 31.15% | 23.9% | 32.6% |
| `Log-Target Ridge` | 7 | — | $24,203 | $9,720 | 16.71% | 59.3% | $28,884 | $10,752 | 19.06% | 12.79% | 57.2% | 67.8% |
| `Linear Regression` | 7 | — | $23,359 | $13,824 | 19.57% | 49.7% | $26,588 | $11,776 | 21.00% | 13.65% | 54.5% | 66.3% |
| `XGBoost (Tuned)` | 9 | $18,421 | $16,144 | $5,640 | 10.91% | 75.7% | — | — | — | — | — | — |
| `Random Forest` | 8 | $19,626 | $15,957 | $5,416 | 10.99% | 73.1% | — | — | — | — | — | — |
| `HistGradientBoosting (Tuned)` | 9 | $18,797 | $15,533 | $5,604 | 10.38% | 77.6% | — | — | — | — | — | — |
| **`CatBoost (Tuned v1.1.0)`** | **9 / 10** | **$17,893** | **$14,256** | **$5,359** | **9.96%** | **77.4%** | **$20,329** | **$6,097** | **12.18%** | **7.28%** | **76.7%** | **84.1%** |

### Conformal Uncertainty Calibration on Locked Test (`n = 472`)
- **80% Nominal Interval**: **`77.33%`** empirical coverage (median width `$21,731` USD)
- **90% Nominal Interval**: **`88.98%`** empirical coverage (median width `$30,790` USD)

---

## 5. System Readiness, Limitations & Known Issues

- **API Status**: `PASSED` — Live FastAPI service verified on `/health`, `/districts`, `/model/info`, `/predict`, `/predict/batch`, and `/openapi.json`.
- **Frontend Status**: `PASSED` — All 5 Streamlit pages verified via automated `AppTest` and live Chrome CDP rendering (`docs/screenshots/`).
- **Deployment Status**: `PREPARED & VERIFIED LOCALLY` — Non-root `Dockerfile` and `scripts/start_production.sh` verified end-to-end on local TCP ports; public cloud push awaits personal GitHub / Hugging Face / Streamlit Cloud OAuth authorization (`docs/DEPLOYMENT.md`).
- **Explicit Limitations (Why This Is a Portfolio Decision-Support System, Not a Certified Bank Appraisal)**:
  1. **Asking-Price Basis**: Reflects public seller asking prices rather than closed notarized transaction records.
  2. **Detached Houses Lack Land Plot Size (`сотки`)**: The `61` detached houses exhibit high dollar RMSE (`$100,171` overall test RMSE vs `$7,343` test MedAE) and bounded tree leaf extrapolation above `$400k` because land-lot acreage is unobserved.
  3. **Peripheral District Sparsity**: `Yangihayot` (27), `Olmazor` (36), and `Uchtepa` (37) have smaller sample sizes, surfaced via conservative reliability scoring.
- **Known Issues**:
  - Benign upstream deprecation warning from `fastapi.testclient` regarding `starlette.testclient` / `httpx2`.

---

## 6. Future Improvements
1. Extract land-plot acreage (`сотки`) for houses and build dedicated residential-complex (`ЖК`) & metro-station proximity tables.
2. Train separate apartment vs detached-house models or hybrid linear-tree leaves (`CatBoost` / `XGBoost` linear trees) to improve `$500k+` luxury extrapolation.
3. Add longitudinal collection snapshots and automated data/concept-drift monitoring.

---

## 7. Git Commit History (`main`)

- `6ff6fb4` — `feat(phase17): add non-root Dockerfile, production startup supervisor, and deployment docs`
- `42feed2` — `test(phase16): complete end-to-end QA, security audit, ruff, and 85-file mypy check`
- `08ec78c` — `feat(phase15): build 5-page Streamlit web application and capture live screenshots`
- `36e322f` — `feat(phase14): build FastAPI REST backend with Pydantic validation and API tests`
- `471772c` — `feat(phase13): export SHA-256 verified production artifacts and inference pipeline`
- `fbef829` — `feat(phase12): calibrate locally-adaptive split conformal intervals and reliability scoring`
- `7511f68` — `feat(phase11): add permutation importance and TreeSHAP model explainability`
- `da0b7db` — `feat(phase10): evaluate champion CatBoost model on locked test set and analyze subgroup errors`
- `9f03fe7` — `feat(phase09): run group-aware Optuna HPO across GBDT models`
- `0be7a1d` — `feat(phase08): engineer spatial/structural features and train 4 advanced GBDT/RF models`
- `ba7c5d3` — `feat(phase07): train and evaluate Scikit-learn baseline models`
- `c9cb653` — `feat(phase06): implement group-stratified, temporal, and geographic holdout splits`
- `4735a52` — `feat(phase05): build leakage-audited modeling dataset and data dictionary`
- `39664ca` / `f40065c` — `feat(phase04): complete exploratory data analysis notebook, 10 figures, and report`
- `c365d67` / `0cfba5f` — `feat(phase03): implement data quality audit, spatial deduplication, and cleaning pipeline`
- `6909e3e` / `dd248de` — `feat(phase02): build resumable collection pipeline and collect 2160 Tashkent listings`
- `64bccf0` / `64708a7` — `docs(phase01): complete legal data source audit and collection strategy`
- `4a30243` / `4d39f09` — `feat(phase00): initialize project architecture, venv config, and governance docs`
