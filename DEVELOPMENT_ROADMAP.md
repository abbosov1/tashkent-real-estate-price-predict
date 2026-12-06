# Development Roadmap — Tashkent Real Estate Price Prediction

Status Legend: `NOT_STARTED` | `IN_PROGRESS` | `BLOCKED` | `TESTING` | `PASSED` | `FAILED`

---

## Phase 0: Project Discovery and Initial Planning — `PASSED`
- [x] Inspect current working directory, filesystem (`fuseblk`), and disk capacity (151 GB free)
- [x] Check existing files/folders and verify no prior user work is overwritten
- [x] Initialize Git repository (`main` branch) and verify Git identity configuration
- [x] Audit Python interpreters and create isolated `.venv` with CPython 3.12.3
- [x] Create modular project directory skeleton
- [x] Author `pyproject.toml`, `requirements.txt`, `.gitignore`, and `.env.example`
- [x] Author `PROJECT_ARCHITECTURE.md`, `DEVELOPMENT_ROADMAP.md`, `PROJECT_STATUS.md`, `CHANGELOG.md`
- [x] Verify installed ML/API/UI/QA dependencies and pass Phase 0 automated environment tests
- [x] Generate `reports/phase_reports/PHASE_00_REPORT.md` and commit Phase 0

## Phase 1: Data Source Research and Collection Strategy — `IN_PROGRESS`
- [ ] Inspect `robots.txt`, Terms of Service, API endpoints, and rate-limit policies for Joymee, OLX.uz, Uybor.uz, and other Tashkent real estate platforms
- [ ] Assess PII exposure, legal permissions, and scraping restrictions for each candidate source
- [ ] Document source-by-source decisions (`APPROVED` / `REJECTED` / `NEEDS_AUTHORIZATION`) in `docs/DATA_SOURCE_RESEARCH.md`
- [ ] Run Phase 1 verification checks and generate `PHASE_01_REPORT.md`

## Phase 2: Data Collection Pipeline — `NOT_STARTED`
- [ ] Implement `src/data_collection/base_collector.py` with rate limiting, retries, and resumable state
- [ ] Implement approved source collector(s), `parser.py`, `validators.py`, `normalizer.py`, `deduplicator.py`, and `pipeline.py`
- [ ] Collect 1,000–3,000 genuine residential property listings from Tashkent with full provenance
- [ ] Store raw and normalized datasets separately and produce collection summary report
- [ ] Run unit/pipeline tests and generate `PHASE_02_REPORT.md`

## Phase 3: Data Quality Audit and Data Cleaning — `NOT_STARTED`
- [ ] Implement multi-stage duplicate and relisted-property cluster detection
- [ ] Validate and normalize USD/UZS prices using documented exchange rate & timestamp
- [ ] Audit and clean area, room count, floor/total_floors, district names, building types, and coordinates
- [ ] Produce missingness, outlier, before/after comparison, and rejected-records reports
- [ ] Run data cleaning tests and generate `PHASE_03_REPORT.md`

## Phase 4: Exploratory Data Analysis — `NOT_STARTED`
- [ ] Build and execute `notebooks/01_exploratory_data_analysis.ipynb` on real cleaned data
- [ ] Generate >=10 publication-grade charts covering price, area, districts, rooms, building types, correlations, missingness, and geography
- [ ] Author plain-English findings and leakage/bias notes in `reports/eda_report.md`
- [ ] Verify notebook execution & chart artifacts and generate `PHASE_04_REPORT.md`

## Phase 5: Dataset Design and Modeling Readiness — `NOT_STARTED`
- [ ] Define target (`price_usd`) and inference-time-available feature schema
- [ ] Perform formal data leakage audit excluding IDs, URLs, timestamps, and price-derived fields
- [ ] Create reproducible dataset builder, `docs/DATA_DICTIONARY.md`, and modeling Parquet dataset with SHA-256 checksum
- [ ] Run schema & leakage unit tests and generate `PHASE_05_REPORT.md`

## Phase 6: Train / Validation / Test Splitting — `NOT_STARTED`
- [ ] Implement `src/data/splitter.py` supporting group-aware duplicate cluster isolation, temporal split analysis, and geographic holdout analysis
- [ ] Lock untouched final test partition for Phase 10
- [ ] Author `reports/data_split_report.md`
- [ ] Run zero-group-leakage & split reproducibility tests and generate `PHASE_06_REPORT.md`

## Phase 7: Baseline Machine Learning Model — `NOT_STARTED`
- [ ] Implement Scikit-learn pipelines for Mean Dummy, Median Dummy, and Ridge/Linear Regression
- [ ] Fit preprocessing strictly on training split and evaluate MAE, RMSE, R², MedAE, MAPE, and threshold accuracy on validation split
- [ ] Generate baseline diagnostic plots, notebook `03_baseline_models.ipynb`, and experiment registry entries
- [ ] Run baseline pipeline tests and generate `PHASE_07_REPORT.md`

## Phase 8: Advanced Model Training — `NOT_STARTED`
- [ ] Implement feature engineering (`02_feature_engineering.ipynb` & `src/features/`) fit strictly on training folds
- [ ] Train and compare Random Forest, XGBoost, CatBoost (native categoricals + early stopping), and HistGradientBoosting on identical splits
- [ ] Author `reports/model_comparison.md` and `04_advanced_models.ipynb`
- [ ] Run advanced model tests and generate `PHASE_08_REPORT.md`

## Phase 9: Hyperparameter Optimization — `NOT_STARTED`
- [ ] Run reproducible group-aware cross-validation HPO (Optuna / RandomizedSearchCV) on top candidate models without touching test set
- [ ] Log all trials, best parameters, and overfitting diagnostics in `reports/hyperparameter_optimization.md`
- [ ] Run HPO verification tests and generate `PHASE_09_REPORT.md`

## Phase 10: Model Evaluation and Error Analysis — `NOT_STARTED`
- [ ] Evaluate selected model once on locked test partition and compare against baselines
- [ ] Compute subgroup metrics by district, price tier, area band, and building type
- [ ] Inspect worst residuals, under/overprediction patterns, and author acceptance policy (`05_model_evaluation.ipynb` & `docs/MODEL_EVALUATION.md`)
- [ ] Run evaluation integrity tests and generate `PHASE_10_REPORT.md`

## Phase 11: Feature Importance and Model Explainability — `NOT_STARTED`
- [ ] Compute native feature importance, permutation importance, and SHAP global & local explanations
- [ ] Generate explainability visualizations and author `reports/model_explainability.md` distinguishing predictive association from causation
- [ ] Run explainability tests and generate `PHASE_11_REPORT.md`

## Phase 12: Model Uncertainty and Reliability — `NOT_STARTED`
- [ ] Implement calibrated prediction intervals (80% and 90% conformalized quantile / residual intervals)
- [ ] Measure empirical coverage and interval width overall, by district, and by price segment
- [ ] Implement feature-completeness & training-density reliability scoring
- [ ] Run calibration tests and generate `PHASE_12_REPORT.md`

## Phase 13: Model Artifacts and Inference Pipeline — `NOT_STARTED`
- [ ] Export versioned model, preprocessor, calibrator, schema, and SHA-256 metadata to `artifacts/`
- [ ] Implement `src/inference/{validation.py,model_loader.py,predictor.py,output_formatter.py}`
- [ ] Verify training-inference parity and strict input rejection on invalid payloads
- [ ] Run inference pipeline tests and generate `PHASE_13_REPORT.md`

## Phase 14: FastAPI Backend Development — `NOT_STARTED`
- [ ] Implement `backend/app/` with `GET /health`, `GET /model/info`, `POST /predict`, `POST /predict/batch`, and `GET /districts`
- [ ] Configure Pydantic v2 schemas, restricted CORS, structured logging, and sanitized error handling
- [ ] Write comprehensive `backend/tests/` suite using `httpx` / `TestClient`
- [ ] Verify live FastAPI server and OpenAPI schema, then generate `PHASE_14_REPORT.md`

## Phase 15: Streamlit Frontend Development — `NOT_STARTED`
- [ ] Build 5-page `frontend/streamlit_app/` (Home, Price Predictor, Market Explorer, Model Insights, About)
- [ ] Integrate with FastAPI backend with graceful fallback/error states, client-side validation, and Plotly visual analytics from real dataset summaries
- [ ] Capture application verification tests and screenshots, then generate `PHASE_15_REPORT.md`

## Phase 16: Complete Testing and Quality Assurance — `NOT_STARTED`
- [ ] Expand and run full data, ML, API, frontend, end-to-end integration, and security test suites
- [ ] Run `pytest`, `ruff`, and `mypy` checks; resolve any defects
- [ ] Author `reports/final_qa_report.md` and generate `PHASE_16_REPORT.md`

## Phase 17: Deployment and Production Preparation — `NOT_STARTED`
- [ ] Audit current free-tier hosting options (Hugging Face Spaces Docker / Streamlit Community Cloud)
- [ ] Create production `Dockerfile`, startup scripts, healthchecks, and deployment configs
- [ ] Verify clean production-like container/local startup end-to-end and document authorization boundaries in `docs/DEPLOYMENT.md`
- [ ] Generate `PHASE_17_REPORT.md`

## Phase 18: Documentation, Portfolio Presentation and Final Audit — `NOT_STARTED`
- [ ] Author comprehensive portfolio `README.md` and complete `docs/` suite (`DATA_COLLECTION.md`, `MODEL_METHODOLOGY.md`, `API_DOCUMENTATION.md`, `LIMITATIONS.md`, etc.)
- [ ] Conduct 10-point final project audit across provenance, leakage, metrics, API, UI, tests, and git history
- [ ] Author `FINAL_PROJECT_REPORT.md` and `PHASE_18_REPORT.md`
