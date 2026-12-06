# Model Comparison Report (Phase 7 Baselines vs Phase 8 Advanced Models)

## 1. Fair Evaluation Protocol
- **Training Split**: `data/processed/train.parquet` (`n = 2192`, `1,236` unique property clusters).
- **Group-Aware Cross-Validation**: 5-fold `StratifiedGroupKFold` strictly inside `train.parquet`.
- **Validation Split**: `data/processed/val.parquet` (`n = 469`, `264` unique property clusters).
- **Locked Final Test Split**: Untouched (`data/processed/test.parquet`).
- **Feature Engineering (`TashkentFeatureEngineer`)**: 27 leakage-free structural, radial distance (`dist_to_center_km`), directional bearing (`bearing_sin`, `bearing_cos`), district-relative size, floor-position, and interaction features fit exclusively on each training fold.
- **Categorical Handling**:
  - `CatBoost Regressor`: Native `cat_features` (`6` categorical columns, zero one-hot encoding) + inner-fold early stopping.
  - `XGBoost Regressor` & `HistGradientBoosting Regressor`: Native histogram categorical splits (`enable_categorical=True` / `categorical_features="from_dtype"`).
  - `Random Forest Regressor`: `OneHotEncoder(handle_unknown="ignore")`.

## 2. Comprehensive Validation & OOF Comparison Table

| Model | 5-Fold CV MAE | 5-Fold CV $R^2$ | Val MAE (USD) | Val RMSE (USD) | Val $R^2$ | Val MedAE | Val MAPE | Val ±15% | Fit Time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **CatBoost Regressor** | $18,059 | 0.5870 | **$14,636** | $48,623 | 0.7427 | $5,422 | 10.09% | 77.4% | 10.74s |
| **XGBoost Regressor** | $18,900 | 0.5381 | **$15,265** | $54,837 | 0.6728 | $5,688 | 10.50% | 75.7% | 1.14s |
| **HistGradientBoosting Regressor** | $19,037 | 0.5397 | **$15,556** | $57,204 | 0.6439 | $5,555 | 10.30% | 79.3% | 2.17s |
| **Random Forest Regressor** | $19,626 | 0.5649 | **$15,957** | $56,359 | 0.6543 | $5,416 | 10.99% | 73.1% | 2.34s |
| Linear Regression | — | — | $23,359 | $49,518 | 0.7332 | $13,824 | 19.57% | 49.7% | 0.04s |
| Log-Target Ridge Regression | — | — | $24,203 | $77,689 | 0.3432 | $9,720 | 16.71% | 59.3% | 0.03s |
| Median Dummy Regressor | — | — | $39,332 | $97,710 | -0.0389 | $20,500 | 30.92% | 30.5% | 0.03s |
| Mean Dummy Regressor | — | — | $45,659 | $95,947 | -0.0018 | $35,461 | 45.54% | 22.2% | 0.13s |

## 3. Key Observations
- All four nonlinear gradient-boosted and ensemble models substantially outperform `Linear Regression` and `Dummy` baselines across MAE, MedAE, MAPE, and percentage of predictions within `±15%`.
- Leading untuned candidate: **`CatBoost Regressor`** (Validation MAE `$14,635.66`, MAPE `10.09%`, Within ±15%: `77.4%`).
- Top candidates (`CatBoost`, `XGBoost`, `HistGradientBoosting`) advance to Phase 9 group-aware hyperparameter optimization.
