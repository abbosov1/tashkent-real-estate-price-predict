# Phase 11 Report

## 1. Phase objective
Explain how the selected tuned `CatBoost Regressor` produces predictions using validation permutation importance, native feature importance, and exact global and local TreeSHAP explanations while explicitly distinguishing correlation, predictive importance, and causation.

## 2. Tasks completed
- Implemented `src/models/explainability.py` and `scripts/run_phase11_explainability.py`.
- Computed 8-repeat permutation importance across all 10 raw user inputs on `val.parquet`.
- Computed exact TreeSHAP values (`log1p(price_usd)`) across all 27 engineered features on `test.parquet` plus single-listing local multiplicative factor breakdowns (`explain_single_property`).
- Generated 3 visualizations in `reports/figures/explainability/` and authored `reports/model_explainability.md`.

## 3. Files created
- `src/models/explainability.py`
- `scripts/run_phase11_explainability.py`
- `reports/figures/explainability/{01_global_feature_importance.png,02_shap_summary_beeswarm.png,03_individual_prediction_explanation.png}`
- `data/reports/explainability_summary.json`
- `reports/model_explainability.md`
- `tests/test_phase11_explainability.py`
- `reports/phase_reports/PHASE_11_REPORT.md` and `docs/phase_reports/PHASE_11_REPORT.md`

## 4. Files modified
- `DEVELOPMENT_ROADMAP.md`, `CHANGELOG.md`

## 5. Data collected or processed
- Top primary input drivers (Validation MAE increase when permuted):
  1. `area`: `+$20,124.00`
  2. `longitude`: `+$5,485.24`
  3. `latitude`: `+$4,572.90`
  4. `rooms`: `+$3,291.90`
  5. `total_floors`: `+$1,413.13`
  6. `condition`: `+$593.63`

## 6. Tests executed
- **Test command**: `.venv/bin/pytest -v tests/test_phase11_explainability.py`
- **Total tests**: 1 (Phase 11 suite; 33 cumulative)
- **Passed tests**: 1
- **Failed tests**: 0
- **Skipped tests**: 0
- **Actual test output summary**: `1 passed in 0.06s`.

## 7. Quality verification
- Verified explanations correspond directly to the selected tuned `CatBoost Regressor`.
- Verified `reports/model_explainability.md` explicitly distinguishes predictive association from causal effect (e.g., `total_floors` proxying modern high-rise residential complexes).

## 8. Problems discovered
- None during Phase 11 execution.

## 9. Problems resolved
- N/A.

## 10. Remaining limitations
- Collinearity between `(latitude, longitude)` and `district` splits marginal permutation credit across spatial features; grouped spatial importance (`latitude + longitude + district`) accounts for the second largest block of predictive power after `area`.

## 11. Git information
- **Current branch**: `main`
- **HEAD commit**: `da0b7db` (prior to Phase 11 commit)
- **Working tree status**: Clean for Phase 11 commit.

## 12. Final phase status
PASSED
