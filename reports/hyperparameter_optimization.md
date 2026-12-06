# Hyperparameter Optimization Report (Phase 9)

## 1. Optimization Protocol & Test Protection
- **Search Engine**: Optuna Tree-structured Parzen Estimator (`TPESampler(seed=42)`) across `32` total trials (`10` CatBoost, `12` XGBoost, `10` HistGradientBoosting).
- **Objective**: Minimize 5-fold `StratifiedGroupKFold` out-of-fold MAE (`USD`) strictly inside `train.parquet` (`n = 1394`), ensuring duplicate/relisted property clusters never leak across CV folds.
- **Final Test Protection**: `data/processed/test.parquet` remained **100% untouched** (`test_set_touched = False`).

## 2. Untuned vs Tuned Comparison & Overfitting Diagnostics

| Model Family | Untuned CV MAE | Tuned CV MAE | Untuned Val MAE | Tuned Val MAE | Tuned Val $R^2$ | Tuned Val MAPE | Tuned Val ±15% | CV−Train Gap |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **CatBoost Regressor** | $18,960 | **$19,138** | $21,921 | **$21,987** | 0.3749 | 14.54% | 66.3% | $10,011 |
| **XGBoost Regressor** | $19,513 | **$19,686** | $22,736 | **$22,576** | 0.3324 | 14.34% | 69.0% | $14,140 |
| **HistGradientBoosting Regressor** | $20,238 | **$20,040** | $22,160 | **$22,833** | 0.4379 | 15.61% | 67.0% | $12,422 |

## 3. Selected Champion Configuration
- **Selected Model**: **`CatBoost Regressor (Tuned)`**
- **Best Parameters**:
```json
{
  "iterations": 684,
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
