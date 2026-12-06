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
| `area` | +$20,124.00 | ±$1,354.93 |
| `longitude` | +$5,485.24 | ±$660.24 |
| `latitude` | +$4,572.90 | ±$844.04 |
| `rooms` | +$3,291.90 | ±$603.49 |
| `total_floors` | +$1,413.13 | ±$633.23 |
| `condition` | +$593.63 | ±$510.19 |
| `district` | +$281.40 | ±$250.25 |
| `property_type` | +$174.19 | ±$84.79 |
| `floor` | +$-166.00 | ±$399.04 |
| `building_type` | +$-328.35 | ±$200.69 |

---

## 3. Global TreeSHAP Engineered Feature Ranking (Top 12)

| Engineered Feature | Mean `|SHAP|` (`log USD`) | Typical Multiplicative Swing |
|---|---:|---:|
| `area` | 0.1067 | ~11.3% |
| `dist_to_center_km` | 0.0988 | ~10.4% |
| `area_vs_district_median` | 0.0517 | ~5.3% |
| `rooms` | 0.0401 | ~4.1% |
| `district` | 0.0338 | ~3.4% |
| `condition` | 0.0332 | ~3.4% |
| `log_area` | 0.0325 | ~3.3% |
| `latitude` | 0.0289 | ~2.9% |
| `property_type` | 0.0226 | ~2.3% |
| `area_per_room` | 0.0167 | ~1.7% |
| `is_high_rise` | 0.0165 | ~1.7% |
| `building_type` | 0.0163 | ~1.6% |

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
