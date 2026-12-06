# Model Comparison Report (Phase 7 Baselines vs Phase 8 Advanced Models)

## 1. Fair Evaluation Protocol
- **Training Split**: `data/processed/train.parquet` (`n = 1394`, `1,236` unique property clusters).
- **Group-Aware Cross-Validation**: 5-fold `StratifiedGroupKFold` strictly inside `train.parquet`.
- **Validation Split**: `data/processed/val.parquet` (`n = 300`, `264` unique property clusters).
- **Locked Final Test Split**: Untouched (`data/processed/test.parquet`).
- **Feature Engineering (`TashkentFeatureEngineer`)**: 27 leakage-free structural, radial distance (`dist_to_center_km`), directional bearing (`bearing_sin`, `bearing_cos`), district-relative size, floor-position, and interaction features fit exclusively on each training fold.
- **Categorical Handling**:
  - `CatBoost Regressor`: Native `cat_features` (`6` categorical columns, zero one-hot encoding) + inner-fold early stopping.
  - `XGBoost Regressor` & `HistGradientBoosting Regressor`: Native histogram categorical splits (`enable_categorical=True` / `categorical_features="from_dtype"`).
  - `Random Forest Regressor`: `OneHotEncoder(handle_unknown="ignore")`.

## 2. Comprehensive Validation & OOF Comparison Table

| Model | 5-Fold CV MAE | 5-Fold CV $R^2$ | Val MAE (USD) | Val RMSE (USD) | Val $R^2$ | Val MedAE | Val MAPE | Val ±15% | Fit Time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **CatBoost Regressor** | $18,960 | 0.5638 | **$21,921** | $85,927 | 0.3815 | $7,812 | 14.49% | 68.7% | 8.72s |
| **HistGradientBoosting Regressor** | $20,238 | 0.5641 | **$22,160** | $82,093 | 0.4354 | $7,479 | 15.10% | 68.0% | 2.53s |
| **XGBoost Regressor** | $19,513 | 0.5512 | **$22,736** | $87,061 | 0.3650 | $7,560 | 14.87% | 68.3% | 1.13s |
| **Random Forest Regressor** | $21,198 | 0.5386 | **$23,751** | $94,088 | 0.2584 | $7,093 | 15.50% | 69.0% | 1.35s |
| Log-Target Ridge Regression | — | — | $25,083 | $80,939 | 0.4512 | $11,992 | 19.66% | 54.7% | 0.03s |
| Linear Regression | — | — | $28,292 | $88,126 | 0.3494 | $11,906 | 22.22% | 52.3% | 0.04s |
| Median Dummy Regressor | — | — | $44,929 | $111,729 | -0.0458 | $23,068 | 35.94% | 24.3% | 0.03s |
| Mean Dummy Regressor | — | — | $48,123 | $109,301 | -0.0008 | $34,977 | 47.40% | 21.7% | 0.25s |

## 3. Key Observations
- All four nonlinear gradient-boosted and ensemble models substantially outperform `Linear Regression` and `Dummy` baselines across MAE, MedAE, MAPE, and percentage of predictions within `±15%`.
- Leading untuned candidate: **`CatBoost Regressor`** (Validation MAE `$21,921.24`, MAPE `14.49%`, Within ±15%: `68.7%`).
- Top candidates (`CatBoost`, `XGBoost`, `HistGradientBoosting`) advance to Phase 9 group-aware hyperparameter optimization.
