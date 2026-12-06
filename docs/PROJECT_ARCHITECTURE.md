# Project Architecture — Tashkent Real Estate Price Prediction

## 1. System Overview

**Tashkent Real Estate Price Prediction** is a modular, reproducible, end-to-end Machine Learning system designed to collect legally accessible residential real estate listings from Tashkent, Uzbekistan, audit and clean property records, engineer leakage-free predictive features, train and compare linear and gradient-boosted tree models, calibrate prediction uncertainty, and serve estimates through a FastAPI REST backend and a multi-page Streamlit web application.

```
┌────────────────────────────────────────────────────────────────────────────┐
│                        1. DATA ACQUISITION LAYER                           │
│  Authorized Public Sources -> Collectors -> Raw Snapshots -> Provenance    │
│  (src/data_collection/: base_collector, parsers, normalizer, deduplicator) │
└───────────────────────────────────────┬────────────────────────────────────┘
                                        │
                                        ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                     2. DATA QUALITY & STORAGE LAYER                        │
│  Schema Validation -> Currency Normalization -> Outlier/Missingness Audit  │
│  data/raw/  ->  data/interim/  ->  data/processed/modeling_dataset.parquet │
└───────────────────────────────────────┬────────────────────────────────────┘
                                        │
                                        ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                   3. SPLITTING, TRAINING & EVALUATION                      │
│  Group-Aware / Temporal / Geographic Splits (src/data/splitter.py)         │
│  Baselines -> Random Forest / XGBoost / CatBoost -> Optuna Tuning          │
│  Explainability (SHAP / Permutation) + Calibrated Conformal Intervals      │
└───────────────────────────────────────┬────────────────────────────────────┘
                                        │
                                        ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                     4. SERIALIZED ARTIFACT REGISTRY                        │
│  artifacts/models/  |  artifacts/preprocessing/  |  artifacts/metadata/    │
│  Deterministic SHA-256 dataset & model checksums + strict schema contract  │
└───────────────────────────────────────┬────────────────────────────────────┘
                                        │
                                        ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                    5. SERVING & PRESENTATION LAYER                         │
│  src/inference/predictor.py  <──  FastAPI Backend (backend/app/)           │
│                                        ▲                                   │
│                                        │ REST / JSON                       │
│                             Streamlit Multi-Page App                       │
│                           (frontend/streamlit_app/)                        │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Directory Layout

```text
Tashkent Real Estate Price Prediction/
├── data/
│   ├── raw/                  # Immutable raw JSONL/Parquet source records & metadata
│   ├── interim/              # Deduplicated and currency-normalized records
│   ├── processed/            # Leakage-audited modeling datasets & split indices
│   ├── external/             # Reference exchange rates & Tashkent district boundaries/centroids
│   └── reports/              # Machine-readable JSON/CSV data quality & collection audits
├── notebooks/
│   ├── 01_exploratory_data_analysis.ipynb
│   ├── 02_feature_engineering.ipynb
│   ├── 03_baseline_models.ipynb
│   ├── 04_advanced_models.ipynb
│   └── 05_model_evaluation.ipynb
├── src/
│   ├── config.py             # Centralized paths, constants, district definitions, seeds
│   ├── data_collection/      # Rate-limited, resumable legal source collectors & parsers
│   ├── data/                 # Data cleaning, validation, dataset builder, group/temporal splitter
│   ├── features/             # Scikit-learn / CatBoost-compatible feature transformers
│   ├── models/               # Baseline trainers, GBDT trainers, HPO, uncertainty, evaluation
│   └── inference/            # Strict input validation, model loader, predictor, formatter
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI application entrypoint & lifespan loader
│   │   ├── config.py         # Environment-driven backend configuration
│   │   ├── api/              # Route handlers (/health, /model/info, /predict, /predict/batch, /districts)
│   │   ├── schemas/          # Pydantic v2 request/response contracts
│   │   ├── services/         # Inference orchestration service
│   │   └── core/             # Structured logging & exception handlers
│   └── tests/                # API unit & integration tests via HTTPX TestClient
├── frontend/
│   └── streamlit_app/        # 5-page Streamlit product UI (Home, Predictor, Explorer, Insights, About)
├── artifacts/
│   ├── models/               # Versioned serialized estimator & quantile/conformal calibrators
│   ├── preprocessing/        # Fitted feature preprocessors
│   └── metadata/             # Model cards, SHA-256 checksums, metrics, experiment registry
├── reports/
│   ├── figures/              # Generated PNG/SVG charts from real validated data
│   ├── phase_reports/        # Mandatory PHASE_00_REPORT.md .. PHASE_18_REPORT.md
│   └── *.md                  # EDA, split, HPO, explainability, QA reports
├── docs/                     # Deep-dive technical documentation & mirrored phase reports
├── tests/                    # End-to-end unit, data, ML, security, and integration test suite
└── scripts/                  # Reproducible CLI entrypoints for pipeline execution
```

---

## 3. Core Architectural Principles

1. **Strict Provenance & Zero Fabrication**: Every training record originates from an audited, legally accessible public listing source with recorded `source`, `listing_id`, `collected_at`, and `source_hash`. Synthetic fixtures live exclusively inside `tests/` and never enter `data/`.
2. **Leakage Prevention by Construction**:
   - Derived target variables (such as `price_per_sqm`) are strictly excluded from model features.
   - Duplicate/near-duplicate property clusters are grouped prior to splitting (`GroupShuffleSplit` / `GroupKFold`) so relisted properties never span train and validation/test partitions.
   - All stateful transformers (imputers, encoders, scalers, target statistics) are fit exclusively on training folds.
   - The final test partition remains locked until Phase 10 evaluation.
3. **Calibrated Uncertainty & Honest Reliability**: Point estimates are accompanied by empirically calibrated prediction intervals (conformalized quantile regression / split conformal calibration) evaluated for marginal and subgroup coverage, plus out-of-distribution/sparsity reliability indicators.
4. **Training-Serving Parity**: Both offline evaluation and online FastAPI endpoints invoke the exact same versioned artifact bundle via `src/inference/predictor.py`, verified with SHA-256 integrity checks before deserialization.
