# Machine Learning Methodology

## 1. Problem Formulation & Target Scaling
- **Objective**: Predict residential property asking price `price_usd` in Tashkent from 10 prediction-time-available structural and spatial inputs.
- **Log-Space Modeling**: Because Tashkent residential prices span `$24,000` to `$2,200,000` (nearly two orders of magnitude) with multiplicative district and renovation premiums, nonlinear models train on $\log(1 + \text{price\_usd})$ and map back to USD via Duan's smearing-corrected $\exp(\hat{y}) - 1$.

## 2. Leakage Prevention Architecture
1. **Excluded Target-Derived Variables**: `price_per_sqm`, `price_uzs`, `price`, `currency`, `source`, `listing_id`, `listing_url`, and timestamps are strictly barred from `MODEL_FEATURES`.
2. **Connected-Component Duplicate Grouping (`property_group_id`)**: Properties within `<= 75m` with matching district, room count, floor, `<= 1.5 m²` area difference, and `<= 12%` price difference (or `>= 0.88` description similarity) are linked via Union-Find so `StratifiedGroupKFold` guarantees relisted units never cross train/validation/test boundaries.
3. **Fold-Isolated Feature Engineering (`TashkentFeatureEngineer`)**: Learns training-only district coordinate centroids, district median areas, and numeric medians inside each CV/training fit, generating 27 engineered features (including Haversine distance & directional sin/cos bearing from Amir Temur Square, `floor_ratio`, `area_per_room`, `is_top_floor`, `is_high_rise`, missingness indicators, and `district_x_btype` / `btype_x_condition` interactions).

## 3. Model Progression & HPO
- **Phase 7 Baselines**: `Mean Dummy`, `Median Dummy`, `Linear Regression`, and `Log-Target Ridge Regression`.
- **Phase 8 Advanced Ensembles**: `Random Forest`, `HistGradientBoosting`, `XGBoost` (native histogram categorical splits), and `CatBoost` (native `cat_features` + inner early stopping).
- **Phase 9 Optuna HPO**: 32 deterministic TPE trials minimizing 5-fold `StratifiedGroupKFold` OOF MAE strictly on `train.parquet` (`n=2,192`), selecting tuned `CatBoost Regressor` (`iterations=697, lr=0.0722, depth=7, l2_leaf_reg=7.29, subsample=0.705, random_strength=2.765`).

## 4. Calibrated Uncertainty & Explainability
- **Locally-Adaptive Split Conformal Intervals**: Normalizes log-price residuals by an out-of-fold local difficulty estimator $\hat{s}(x)$ and calibrates finite-sample 80% and 90% quantiles on `val.parquet` (`n=469`).
- **Exact TreeSHAP**: Decomposes every prediction into additive log-price feature contributions converted to intuitive multiplicative percentage effects.
