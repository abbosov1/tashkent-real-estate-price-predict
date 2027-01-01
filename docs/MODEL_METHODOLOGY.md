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
- **Phase 9 Optuna HPO**: 32 deterministic TPE trials minimized 5-fold `StratifiedGroupKFold` OOF MAE inside `train.parquet` (`n=2,192`). Final model-family selection used equal weights on tuned CV MAE and `val.parquet` MAE, yielding the tuned `CatBoost Regressor` (`iterations=697, lr=0.0722, depth=7, l2_leaf_reg=7.29, subsample=0.705, random_strength=2.765`).

## 4. Calibrated Uncertainty & Explainability
- **Locally-Adaptive Split Conformal Intervals**: Normalizes log-price residuals by an out-of-fold local difficulty estimator $\hat{s}(x)$ and computes nominal 80% and 90% quantiles on `val.parquet` (469 rows in the exported model metadata). These are empirical historical intervals; the original calibration protocol does not establish a formal prospective coverage guarantee (see below).
- **Exact TreeSHAP**: Decomposes every prediction into additive log-price feature contributions converted to intuitive multiplicative percentage effects.

## 5. Uncertainty Protocol Audit

Read-only audit of the existing v1.1.0 estimator and saved evaluations at source commit `29ca0dc613e6dbf12aef7df2d55533bc93d0b80d`. No data, model, interval, or serving code changed.

### Model selection and calibration were not independent

[HPO source, lines 326–330](https://github.com/abbosov1/tashkent-real-estate-price-predict/blob/29ca0dc613e6dbf12aef7df2d55533bc93d0b80d/src/models/hpo.py#L326-L330) selected the champion using 50% tuned group-CV MAE and 50% validation MAE. The [uncertainty audit, lines 225–249](https://github.com/abbosov1/tashkent-real-estate-price-predict/blob/29ca0dc613e6dbf12aef7df2d55533bc93d0b80d/src/models/uncertainty.py#L225-L249) and [artifact exporter, lines 56–85](https://github.com/abbosov1/tashkent-real-estate-price-predict/blob/29ca0dc613e6dbf12aef7df2d55533bc93d0b80d/src/inference/model_loader.py#L56-L85) then reused that same `val.parquet` file to calibrate the selected model's residual quantiles (469 listings / 392 groups per the [split report](https://github.com/abbosov1/tashkent-real-estate-price-predict/blob/29ca0dc613e6dbf12aef7df2d55533bc93d0b80d/reports/data_split_report.md#L13-L15)). The historical test remained separate from model selection and calibration, but the calibration set was not independent of model-family selection. CatBoost also ranks first by train-only CV in the [saved HPO results](https://github.com/abbosov1/tashkent-real-estate-price-predict/blob/29ca0dc613e6dbf12aef7df2d55533bc93d0b80d/data/reports/hpo_summary.json); that retrospective observation does not restore calibration independence.

Standard split-conformal coverage relies on exchangeability between calibration and future examples with a predictor fixed independently of calibration. Relisted-property observations within groups and future market shifts may violate row-level exchangeability. In addition, [interval construction](https://github.com/abbosov1/tashkent-real-estate-price-predict/blob/29ca0dc613e6dbf12aef7df2d55533bc93d0b80d/src/models/uncertainty.py#L130-L139) clips log half-widths to 0.05–1.25; the upper cap can narrow intervals relative to an unclipped conformal quantile. Do not interpret these nominal targets as formal finite-sample guarantees, individual confidence scores, or guaranteed subgroup coverage.

### Which historical evidence applies to each model?

| Fixed estimator and historical cohort | Nominal 80% covered | Nominal 90% covered |
|---|---:|---:|
| Native CatBoost v1.1.0, historical mixed-type test (472 rows) | 365/472 (77.33%) | 420/472 (88.98%) |
| Default browser Ridge, previously inspected compatible newer apartment subset (51 of 65 rows) | 25/51 (49.02%) | 33/51 (64.71%) |
| Native CatBoost v1.1.0, same compatible newer apartment subset | 38/51 (74.51%) | 41/51 (80.39%) |

The optional browser CatBoost is the learned-only portable export of the native point and spread models, not a new model fit. The [browser export](https://github.com/abbosov1/tashkent-real-estate-price-predict/blob/29ca0dc613e6dbf12aef7df2d55533bc93d0b80d/scripts/export_browser_catboost.py) pins native point SHA-256 `9f5a2fed042d04acef986aace1dc3cb5796ce671543f99b66c0bb5043b72e2c7` and interval SHA-256 `59b957d01014d12675ad46eac5e5bb9290dd1235970ceec9903af44b86d66f5c` and exports the original spread trees/quantiles. The default [browser Ridge formula](https://github.com/abbosov1/tashkent-real-estate-price-predict/blob/29ca0dc613e6dbf12aef7df2d55533bc93d0b80d/webapp/index.html#L375-L408) instead uses its own log-price coefficients and scalar q80/q90; the CatBoost test results do not describe Ridge.

Evidence: the [saved uncertainty summary](https://github.com/abbosov1/tashkent-real-estate-price-predict/blob/29ca0dc613e6dbf12aef7df2d55533bc93d0b80d/data/reports/uncertainty_summary.json) (Git blob `91c1b5ac408137a872aa09f1fd350eea6b9f04ea`) reconstructs the stated 472-row numerator/denominator pairs from both district and price-segment tables. The [existing newer-listing comparison](https://github.com/abbosov1/tashkent-real-estate-price-predict/blob/29ca0dc613e6dbf12aef7df2d55533bc93d0b80d/BROWSER-CATBOOST-20261228.md#L9-L18) (Git blob `79a2243ed98acfb4badc02adb4bd5b687afec759`) evaluated 51 compatible rows among 65 already inspected asking-price listings, excluding 13 with unknown condition and one outside browser numeric limits. That comparison is descriptive, not a fresh independent test; the separate seven house candidates are outside current serving scope. Neither cohort evaluates closing transaction prices. No 472-row apartment-only coverage is reported; the current apartment-only service must not be assigned that mixed-type coverage as its own measured rate.

The [historical report](https://github.com/abbosov1/tashkent-real-estate-price-predict/blob/29ca0dc613e6dbf12aef7df2d55533bc93d0b80d/reports/uncertainty_report.md) retains earlier 1,394/300/301 train/calibration/test count text, and the summary's methodology string says n=300. The [v1.1.0 manifest](https://github.com/abbosov1/tashkent-real-estate-price-predict/blob/29ca0dc613e6dbf12aef7df2d55533bc93d0b80d/artifacts/metadata/model_metadata.json) (Git blob `1d5a19667ba28b4511e6cea13d8e5e5868d64037`) identifies 2,192 training rows and 469 calibration rows, while the subgroup counts in the saved summary total 472 test rows. The discrepancy is preserved explicitly rather than silently rewriting historical report or artifact provenance. These are read-only checks of pinned records, not a rerun of model inference.

### Gate before promoting recalibrated intervals or a replacement model

Prospectively reserve a group-disjoint apartment calibration set not used in any fit, feature selection, model-family selection or hyperparameter tuning. Either select models entirely by training-group CV with a separately reserved calibration set, or reserve independent calibration groups from the eligible development population before refitting. Do not tune on the already examined 472 historical test rows, 65 newer apartment observations or seven house observations. Keep them frozen as historical comparisons.

Use a new, lawful, later and group-disjoint apartment holdout, with verified asking-price labels, for promotion decisions. Predeclare the protocol and report point MAE/MdAPE, interval coverage and widths on the same cases, by adequately supported district, apartment price/area segment, and time window. Compare candidate and current estimators at the same nominal targets; report sparse segments separately without a coverage guarantee. Assess how any interval clipping, relisting groups and time shift affect empirical coverage before changing the serving model. No new accuracy or coverage claim is made by this audit.
