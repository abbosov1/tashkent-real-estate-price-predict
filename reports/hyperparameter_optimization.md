# Hyperparameter Optimization Report (Phase 9)

## 1. Optimization Protocol & Test Protection
- **Search Engine**: Optuna Tree-structured Parzen Estimator (`TPESampler(seed=42)`) across `32` total trials (`10` CatBoost, `12` XGBoost, `10` HistGradientBoosting).
- **Objective**: Minimize 5-fold `StratifiedGroupKFold` out-of-fold MAE (`USD`) strictly inside `train.parquet` (`n = 2192`), ensuring duplicate/relisted property clusters never leak across CV folds.
- **Final Test Protection**: `data/processed/test.parquet` remained **100% untouched** (`test_set_touched = False`).

## 2. Untuned vs Tuned Comparison & Overfitting Diagnostics

| Model Family | Untuned CV MAE | Tuned CV MAE | Untuned Val MAE | Tuned Val MAE | Tuned Val $R^2$ | Tuned Val MAPE | Tuned Val ±15% | CV−Train Gap |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **CatBoost Regressor** | $18,059 | **$17,893** | $14,636 | **$14,256** | 0.7607 | 9.96% | 77.4% | $8,244 |
| **HistGradientBoosting Regressor** | $19,037 | **$18,797** | $15,556 | **$15,533** | 0.6217 | 10.38% | 77.6% | $11,565 |
| **XGBoost Regressor** | $18,900 | **$18,421** | $15,265 | **$16,144** | 0.6081 | 10.91% | 75.7% | $9,733 |

## 3. Selected Champion Configuration
- **Selected Model**: **`CatBoost Regressor (Tuned)`**
- **Best Parameters**:
```json
{
  "iterations": 697,
  "learning_rate": 0.07215964178207647,
  "depth": 7,
  "l2_leaf_reg": 7.293696705370003,
  "subsample": 0.7051461235739506,
  "random_strength": 2.7652378632447703
}
```

## 4. Overfitting Risk Assessment
- Figure `reports/figures/hpo/01_hpo_trials_and_overfitting.png` tracks CV MAE against the train-to-CV generalization gap (`CV MAE - Train MAE`).
- Deeper trees (`depth >= 8`) with weak L2 regularization reduced training MAE aggressively while degrading out-of-fold MAE; TPE converged toward moderate tree depths, non-trivial L2 leaf regularization, and subsampling (`< 0.95`), keeping validation MAE closely aligned with 5-fold CV MAE.
