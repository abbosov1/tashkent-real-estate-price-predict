# Phase 7 Baseline Machine Learning Models Report

## 1. Methodology & Leakage Prevention
- All baselines are implemented as Scikit-learn `Pipeline` objects combining a `ColumnTransformer` (`SimpleImputer(strategy="median", add_indicator=True)` + `StandardScaler` on numeric columns; `SimpleImputer(strategy="most_frequent")` + `OneHotEncoder(handle_unknown="ignore")` on categorical columns) with the estimator.
- All imputers, scalers, and encoders were fit **exclusively** on `train.parquet` (`n = 2192`) and evaluated on `val.parquet` (`n = 469`). `test.parquet` remained untouched.

## 2. Validation Metrics Comparison

| Model | MAE (USD) | RMSE (USD) | $R^2$ | MedAE (USD) | MAPE (%) | Within ±15% | Within ±20% |
|---|---:|---:|---:|---:|---:|---:|---:|
| Linear Regression | $23,358.78 | $49,518.49 | 0.7332 | $13,823.96 | 19.57% | 49.7% | 61.4% |
| Log-Target Ridge Regression | $24,203.46 | $77,688.61 | 0.3432 | $9,719.83 | 16.71% | 59.3% | 73.3% |
| Median Dummy Regressor | $39,331.77 | $97,709.97 | -0.0389 | $20,500.00 | 30.92% | 30.5% | 41.6% |
| Mean Dummy Regressor | $45,658.94 | $95,946.97 | -0.0018 | $35,461.34 | 45.54% | 22.2% | 27.3% |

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
