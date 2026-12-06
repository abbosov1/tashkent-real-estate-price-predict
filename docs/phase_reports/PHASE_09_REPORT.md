# Phase 09 Report

## 1. Phase objective
Perform reproducible, group-aware hyperparameter optimization on top candidate GBDT models (`CatBoost`, `XGBoost`, `HistGradientBoosting`) without touching the locked test set, logging every trial and assessing overfitting risk.

## 2. Tasks completed
- Implemented `src/models/hpo.py` and `scripts/run_hpo.py` using Optuna `TPESampler(seed=42)` over 5-fold `StratifiedGroupKFold` (`groups=property_group_id`) on `train.parquet`.
- Executed 32 trials (`10` CatBoost, `12` XGBoost, `10` HistGradientBoosting), logging every trial's CV MAE, Train MAE, and overfitting gap to `data/reports/hpo_trials.csv`.
- Generated `reports/hyperparameter_optimization.md`, `data/reports/hpo_summary.json`, and `reports/figures/hpo/01_hpo_trials_and_overfitting.png`.

## 3. Files created
- `src/models/hpo.py`
- `scripts/run_hpo.py`
- `data/reports/{hpo_trials.csv,hpo_summary.json}`
- `reports/figures/hpo/01_hpo_trials_and_overfitting.png`
- `reports/hyperparameter_optimization.md`
- `tests/test_phase09_hpo.py`
- `reports/phase_reports/PHASE_09_REPORT.md` and `docs/phase_reports/PHASE_09_REPORT.md`

## 4. Files modified
- `artifacts/metadata/experiment_registry.{json,csv}`, `DEVELOPMENT_ROADMAP.md`, `CHANGELOG.md`

## 5. Data collected or processed
- Selected Champion: **`CatBoost Regressor (Tuned)`** (`iterations=684, learning_rate=0.0722, depth=7, l2_leaf_reg=7.29, subsample=0.705, random_strength=2.765`)
  - 5-Fold CV: MAE `$19,137.55`, MedAE `$7,011.21`, MdAPE `8.11%`, Within ±20%: `80.99%`
  - Validation: MAE `$21,987.32`, MAPE `14.54%`, Within ±20%: `78.33%`
  - Lowest train-to-CV overfitting gap (`$10,011` vs `$14,140` XGBoost and `$12,422` HistGBDT).
- `XGBoost` improved Val MAE from `$22,736.09` -> `$22,575.91` (Val MAPE `14.34%`, MedAE `$6,872.70`).

## 6. Tests executed
- **Test command**: `.venv/bin/pytest -v tests/test_phase09_hpo.py`
- **Total tests**: 1 (Phase 9 suite; 31 cumulative)
- **Passed tests**: 1
- **Failed tests**: 0
- **Skipped tests**: 0
- **Actual test output summary**: `1 passed in 1.12s` (verified all 11 Phase 7–9 registry entries have `test_metrics == None`).

## 7. Quality verification
- Verified `test.parquet` was never loaded during optimization (`test_set_touched == False`).
- Verified early stopping and heavy L2 leaf regularization (`l2_leaf_reg=7.29`) mitigated tree-depth overfitting.

## 8. Problems discovered
- Marginal gains plateaued quickly because CatBoost's native categorical priors were already well-conditioned, confirming our stopping criterion at 32 trials.

## 9. Problems resolved
- Stopped optimization cleanly rather than overfitting hyperparameters to validation noise.

## 10. Remaining limitations
- Unbiased generalization on locked `test.parquet` (`n=301`) is evaluated in Phase 10.

## 11. Git information
- **Current branch**: `main`
- **HEAD commit**: `0be7a1d` (prior to Phase 9 commit)
- **Working tree status**: Clean for Phase 9 commit.

## 12. Final phase status
PASSED
