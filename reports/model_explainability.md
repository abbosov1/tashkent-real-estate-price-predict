# Model Explainability and Feature Influence Report (Phase 11)

## 1. Selected Model Explained
- **Model**: `CatBoost Regressor (Tuned Champion)`
- **Explanation Methods**:
  1. Validation **Permutation Importance** across the 10 raw user-facing input features (`val.parquet`).
  2. Exact **TreeSHAP** (`shap_values` in `log1p(price_usd)` space) across all 27 engineered features (`test.parquet`).
  3. **Individual Local Attribution** decomposing single property predictions into multiplicative feature effects.

---

## 2. Primary Input Permutation Importance (`Validation MAE Increase`)

| Primary Input Feature | Mean MAE Increase When Permuted (USD) | Std Across Repeats (USD) |
|---|---:|---:|
| `area` | +$26,064.58 | ±$710.46 |
| `rooms` | +$7,351.85 | ±$314.41 |
| `latitude` | +$7,005.16 | ±$396.73 |
| `longitude` | +$5,949.71 | ±$351.04 |
| `condition` | +$3,507.86 | ±$442.82 |
| `total_floors` | +$2,776.02 | ±$360.13 |
| `district` | +$1,993.97 | ±$742.07 |
| `building_type` | +$1,379.55 | ±$197.24 |
| `floor` | +$1,144.66 | ±$231.17 |
| `property_type` | +$972.98 | ±$74.88 |

---

## 3. Global TreeSHAP Engineered Feature Ranking (Top 12)

| Engineered Feature | Mean `|SHAP|` (`log USD`) | Typical Multiplicative Swing |
|---|---:|---:|
| `area_vs_district_median` | 0.1000 | ~10.5% |
| `log_area` | 0.0873 | ~9.1% |
| `dist_to_center_km` | 0.0829 | ~8.7% |
| `district` | 0.0540 | ~5.5% |
| `area` | 0.0537 | ~5.5% |
| `rooms` | 0.0370 | ~3.8% |
| `latitude` | 0.0326 | ~3.3% |
| `condition` | 0.0294 | ~3.0% |
| `btype_x_condition` | 0.0237 | ~2.4% |
| `property_type` | 0.0216 | ~2.2% |
| `total_floors` | 0.0206 | ~2.1% |
| `area_per_room` | 0.0205 | ~2.1% |

---

## 4. Domain Analysis of Feature Drivers
1. **Property Area (`area`, `log_area`, `area_vs_district_median`)**: Dominant driver of total property value. Permuting `area` causes the largest jump in dollar MAE, and TreeSHAP shows smooth monotonic log-price scaling with floorplate size.
2. **Location & District (`latitude`, `longitude`, `dist_to_center_km`, `district`, `bearing_sin/cos`)**: Spatial features jointly form the second pillar of valuation. Proximity to Tashkent's central core (`dist_to_center_km` toward Amir Temur Square / Mirabad / Yakkasaroy) strongly shifts predictions upward, while peripheral bearings toward Sergeli / Yangihayot / Bektemir shift estimates downward.
3. **Renovation Condition & Building Type (`condition`, `building_type`, `btype_x_condition`)**: `Euro / Modern` renovations contribute substantial positive SHAP values compared to `Shell / Rough finish` (`коробка`) or `Needs renovation`.
4. **Room Count & Floor Position (`rooms`, `area_per_room`, `total_floors`, `floor`, `floor_ratio`)**: Higher `total_floors` proxies modern high-rise residential complexes, while `floor_ratio` and `area_per_room` refine layout desirability.

---

## 5. Correlation vs Predictive Importance vs Causation (Critical Caveat)
- **Predictive Association != Causation**: High SHAP or permutation importance means the trained model relies on that feature to reduce out-of-sample prediction error given the observational listing distribution — **it does not prove causal effect**.
- For example, `total_floors` has positive SHAP weight in several districts not because adding floors physically makes a unit worth more, but because 12–16 story towers in Tashkent correlate with newly built business-class residential complexes (`ЖК`) equipped with underground parking and modern elevators. Similarly, `district` proxies unobserved neighborhood amenities, school quality, metro access, and land values.
