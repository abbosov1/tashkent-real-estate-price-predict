# Phase 7 Baseline Machine Learning Models Report

## 1. Methodology & Leakage Prevention
- All baselines are implemented as Scikit-learn `Pipeline` objects combining a `ColumnTransformer` (`SimpleImputer(strategy="median", add_indicator=True)` + `StandardScaler` on numeric columns; `SimpleImputer(strategy="most_frequent")` + `OneHotEncoder(handle_unknown="ignore")` on categorical columns) with the estimator.
- All imputers, scalers, and encoders were fit **exclusively** on `train.parquet` (`n = 1394`) and evaluated on `val.parquet` (`n = 300`). `test.parquet` remained untouched.

## 2. Validation Metrics Comparison

| Model | MAE (USD) | RMSE (USD) | $R^2$ | MedAE (USD) | MAPE (%) | Within ±15% | Within ±20% |
|---|---:|---:|---:|---:|---:|---:|---:|
| Log-Target Ridge Regression | $25,082.98 | $80,939.14 | 0.4512 | $11,992.44 | 19.66% | 54.7% | 66.7% |
| Linear Regression | $28,292.13 | $88,126.13 | 0.3494 | $11,905.53 | 22.22% | 52.3% | 60.0% |
| Median Dummy Regressor | $44,929.21 | $111,728.81 | -0.0458 | $23,068.50 | 35.94% | 24.3% | 36.0% |
| Mean Dummy Regressor | $48,122.87 | $109,300.63 | -0.0008 | $34,976.55 | 47.40% | 21.7% | 27.3% |

## 3. Metric Definitions & Mathematical Interpretation
- **MAE (Mean Absolute Error)**: Average dollar deviation $|y - \hat{y}|$ in USD; directly interpretable as typical dollar error across all price segments.
- **RMSE (Root Mean Squared Error)**: Penalizes large dollar errors quadratically, making it sensitive to upper-tier luxury houses/penthouses (`$400k–$2.2M`).
- **$R^2$ (Coefficient of Determination)**: Share of variance in `price_usd` explained relative to predicting the validation mean.
- **MedAE (Median Absolute Error)**: 50th-percentile absolute dollar error, robust to extreme luxury outliers.
- **MAPE (Mean Absolute Percentage Error)**: Average $|y - \hat{y}| / y$. Valid here because all validated sale prices exceed `$24,000` (zero division impossible), though MAPE asymmetrically penalizes over-predicting lower-priced apartments (as seen in `Mean Dummy Regressor`).
- **Within ±15% / ±20%**: Share of validation properties whose predicted price lands within practical real-estate market tolerance bands.

## 4. Diagnostic Insights
1. `Median Dummy Regressor` beats `Mean Dummy Regressor` on MAE and MAPE because the right-skewed luxury tail pulls the mean (`~$110k`) above the typical apartment (`~$90k`).
2. `Linear Regression` substantially reduces MAE and raises $R^2$ over dummy baselines, confirming strong linear signal in `area`, `district`, and `condition`, while `Log-Target Ridge Regression` further improves relative accuracy (`MAPE`, `MedAE`, `Within ±15%`) by modeling multiplicative district/condition premiums (`log1p(price_usd)`).
3. Residual plots (`02_baseline_residuals.png`) reveal clear nonlinearity and heteroscedasticity on large apartments and houses, motivating tree-based ensembles in Phase 8.
