# Phase 10 Report

## 1. Phase objective
Evaluate the Phase 9 selected champion model once on the untouched `test.parquet` (`n = 301`), compare against simple baselines on identical unseen data, analyze subgroup performance across districts, price tiers, area bands, and building types, inspect the 10 worst individual errors, and establish an honest model acceptance policy.

## 2. Tasks completed
- Implemented `src/models/evaluation.py` and `scripts/run_phase10_evaluation.py`.
- Evaluated `CatBoost Regressor (Tuned)` and all 4 Phase 7 baselines on locked `test.parquet`.
- Evaluated chronological temporal generalization (`temporal_train` -> `temporal_test`) and Leave-One-District-Out spatial holdouts.
- Executed `notebooks/05_model_evaluation.ipynb` and authored `docs/MODEL_EVALUATION.md` & `reports/model_evaluation_report.md`.

## 3. Files created
- `src/models/evaluation.py`
- `scripts/run_phase10_evaluation.py`
- `notebooks/05_model_evaluation.ipynb`
- `reports/figures/evaluation/{01_test_actual_vs_pred_and_residuals.png,02_test_error_by_district_and_segment.png}`
- `data/reports/final_test_evaluation.json`
- `reports/model_evaluation_report.md` and `docs/MODEL_EVALUATION.md`
- `tests/test_phase10_evaluation.py`
- `reports/phase_reports/PHASE_10_REPORT.md` and `docs/phase_reports/PHASE_10_REPORT.md`

## 4. Files modified
- `artifacts/metadata/experiment_registry.{json,csv}`, `DEVELOPMENT_ROADMAP.md`, `CHANGELOG.md`

## 5. Data collected or processed
- Locked Test Set (`n = 301`) comparison:
  - **`CatBoost Regressor (Tuned)`**: MAE **`$20,480.22`**, MedAE **`$7,342.58`**, RMSE `$100,171.29`, $R^2 = 0.4435$, MAPE **`13.62%`**, MdAPE **`8.28%`**, Within ±15%: **`70.43%`**, Within ±20%: **`79.73%`**
  - `Log-Target Ridge Regression`: MAE `$21,801.30`, MedAE `$11,004.11`, MAPE `17.18%`, MdAPE `10.95%`, Within ±15%: `59.80%`
  - `Linear Regression`: MAE `$26,263.00`, MedAE `$12,432.37`, MAPE `21.12%`, MdAPE `14.77%`, Within ±15%: `51.16%`
  - `Median Dummy Regressor`: MAE `$41,720.12`, MedAE `$21,607.00`, MAPE `33.50%`, Within ±15%: `28.57%`

## 6. Tests executed
- **Test command**: `.venv/bin/pytest -v tests/test_phase10_evaluation.py`
- **Total tests**: 1 (Phase 10 suite; 32 cumulative)
- **Passed tests**: 1
- **Failed tests**: 0
- **Skipped tests**: 0
- **Actual test output summary**: `1 passed in 0.07s`.

## 7. Quality verification
- Verified `CatBoost` outperforms every baseline on Test MAE, MedAE (`-40.9%` vs Linear), MAPE (`13.62%` vs `21.12%`), MdAPE (`8.28%`), and ±15% / ±20% accuracy.
- Documented honestly why tree RMSE (`$100,171`) is higher than regularized log-linear RMSE (`$58,744`) on `test.parquet`: detached luxury `House` records lack land-plot size (`сотки`) and hit bounded tree leaf extrapolation on extreme `$500k–$2.2M` mansions (`CONDITIONAL_ACCEPTANCE` with explicit reliability warnings on `House` and luxury tiers).

## 8. Problems discovered
- Detached `House` listings (`61` total in dataset) lack land acreage (`сотки`), accounting for 7 of the 10 largest dollar residuals.

## 9. Problems resolved
- Preserved all difficult examples without deletion and wired `property_type != "Apartment"` and `area` percentiles directly into Phase 12's reliability tier & local uncertainty scaler.

## 10. Remaining limitations
- Asking-price basis and unobserved land acreage on houses remain structural dataset boundaries.

## 11. Git information
- **Current branch**: `main`
- **HEAD commit**: `9f03fe7` (prior to Phase 10 commit)
- **Working tree status**: Clean for Phase 10 commit.

## 12. Final phase status
PASSED
