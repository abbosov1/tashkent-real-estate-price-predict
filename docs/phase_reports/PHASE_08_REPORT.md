# Phase 08 Report

## 1. Phase objective
Implement leakage-free domain feature engineering and train/compare four nonlinear models (`Random Forest Regressor`, `XGBoost Regressor`, `CatBoost Regressor`, and `HistGradientBoosting Regressor`) on identical group-aware splits.

## 2. Tasks completed
- Implemented `TashkentFeatureEngineer` in `src/features/engineering.py` (27 spatial, radial-distance, directional-bearing, floor-position, missingness-indicator, and interaction features learned strictly from training folds).
- Implemented `src/models/advanced.py` and `scripts/run_advanced_models.py` using native `cat_features` + inner-fold early stopping for CatBoost and native histogram categorical splits for XGBoost and HistGradientBoosting.
- Executed `notebooks/02_feature_engineering.ipynb` and `notebooks/04_advanced_models.ipynb`, and generated `reports/model_comparison.md` + `reports/figures/advanced/01_model_comparison_mae_r2.png`.

## 3. Files created
- `src/features/engineering.py`
- `src/models/advanced.py`
- `scripts/run_advanced_models.py`
- `notebooks/{02_feature_engineering.ipynb,04_advanced_models.ipynb}`
- `reports/figures/advanced/01_model_comparison_mae_r2.png`
- `data/reports/advanced_models_results.json`
- `reports/model_comparison.md`
- `tests/test_phase08_advanced.py`
- `reports/phase_reports/PHASE_08_REPORT.md` and `docs/phase_reports/PHASE_08_REPORT.md`

## 4. Files modified
- `artifacts/metadata/experiment_registry.{json,csv}`, `DEVELOPMENT_ROADMAP.md`, `CHANGELOG.md`

## 5. Data collected or processed
- 5-Fold Group-CV (`n=1,394`) and Validation (`n=300`) results:
  - `CatBoost Regressor`: CV MAE `$18,960.40`, Val MAE `$21,921.24`, Val MedAE `$7,811.95`, Val MAPE `14.49%`, Val MdAPE `8.42%`, Within ±15%: `68.67%`
  - `HistGradientBoosting Regressor`: CV MAE `$20,238.42`, Val MAE `$22,159.67`, Val MAPE `15.10%`, Within ±15%: `68.00%`
  - `XGBoost Regressor`: CV MAE `$19,512.71`, Val MAE `$22,736.09`, Val MAPE `14.87%`, Within ±15%: `68.33%`
  - `Random Forest Regressor`: CV MAE `$21,197.68`, Val MAE `$23,751.39`, Val MAPE `15.50%`, Within ±15%: `69.00%`

## 6. Tests executed
- **Test command**: `.venv/bin/pytest -v tests/test_phase08_advanced.py`
- **Total tests**: 2 (Phase 8 suite; 30 cumulative)
- **Passed tests**: 2
- **Failed tests**: 0
- **Skipped tests**: 0
- **Actual test output summary**: `2 passed in 3.24s`.

## 7. Quality verification
- Verified missing coordinates/rooms/floors at inference time are imputed strictly using `train.parquet` district centroids/medians.
- Verified all 4 nonlinear models significantly outperform Phase 7 baselines (`CatBoost` reduced Val MAE from `$28,292` Linear / `$25,083` Log-Ridge to `$21,921` and MAPE from `22.22%` to `14.49%`).

## 8. Problems discovered
- Default `XGBRegressor(..., enable_categorical=True, n_jobs=-1)` suffered severe OpenMP thread contention on 36-level interaction categoricals (`district_x_btype`).

## 9. Problems resolved
- Bounded `max_cat_to_onehot=4, max_cat_threshold=12, n_jobs=2` in XGBoost and `thread_count=4` in CatBoost, reducing 5-fold CV runtime to `5.78s` for XGBoost and `19.97s` for CatBoost.

## 10. Remaining limitations
- Default hyperparameters are untuned; Phase 9 optimizes regularization, learning rate, depth, and subsampling via Optuna TPE.

## 11. Git information
- **Current branch**: `main`
- **HEAD commit**: `ba7c5d3` (prior to Phase 8 commit)
- **Working tree status**: Clean for Phase 8 commit.

## 12. Final phase status
PASSED
