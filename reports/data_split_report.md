# Data Splitting & Final Test Protection Report

- **Generated At**: `2026-12-06T17:03:11.604918+00:00`
- **Deterministic Random Seed**: `42`
- **Zero Duplicate-Group Leakage Verified**: `True`

## 1. Primary Evaluation Split (Group-Aware + District-Stratified)

Real estate portals contain relisted and multi-agency near-duplicate apartments. Using naive `train_test_split` would place near-identical units into both training and test sets, artificially inflating $R^2$ and deflating MAE. We therefore partition using `StratifiedGroupKFold` (`groups=property_group_id`, `y=district`):

| Partition | Rows | Share | Unique Property Clusters | Districts Present | Median Price (USD) | Mean Price (USD) | SHA-256 |
|---|---:|---:|---:|---:|---:|---:|---|
| **Train** | 2192 | 69.96% | 1846 | 12 | $89,500 | $112,461 | `9dafe9ae4146...` |
| **Validation** | 469 | 14.97% | 392 | 12 | $87,311 | $108,415 | `e92cf8bec298...` |
| **Locked Test** | 472 | 15.07% | 394 | 12 | $87,958 | $114,041 | `9c3f259577e3...` |

### District Balance Across Primary Splits

| District | Train | Validation | Locked Test |
|---|---:|---:|---:|
| Bektemir | 225 | 48 | 48 |
| Chilonzor | 57 | 12 | 13 |
| Mirabad | 235 | 51 | 51 |
| Mirzo Ulugbek | 581 | 124 | 125 |
| Olmazor | 84 | 18 | 18 |
| Sergeli | 41 | 8 | 8 |
| Shayxontohur | 36 | 8 | 7 |
| Uchtepa | 27 | 6 | 5 |
| Yakkasaroy | 90 | 19 | 21 |
| Yangihayot | 20 | 4 | 5 |
| Yashnobod | 672 | 144 | 144 |
| Yunusobod | 124 | 27 | 27 |

---

## 2. Temporal Split Strategy (`Realt24` Timestamped Subset)
- Because `Tashkent Etagi` catalog pages do not expose publication timestamps (`published_at = null`), whereas `Realt24.uz` provides exact UTC `publishedAt` timestamps (`n = 531`), we persist a dedicated chronological split (`temporal_train.parquet`: `372`, `temporal_val.parquet`: `78`, `temporal_test.parquet`: `81`) ordered by earliest group publication timestamp to audit forward-in-time stability without fabricating timestamps for Etagi records.

---

## 3. Geographic Generalization Holdout (`Leave-One-District-Out`)
To test how spatial coordinate features (`latitude`, `longitude`, radial distance to center) generalize to unseen administrative districts where sample sizes (`>= 100` rows in Train+Val) permit meaningful evaluation:

| Held-Out District | In-Sample Train Rows | Held-Out District Rows |
|---|---:|---:|
| Bektemir | 2388 | 273 |
| Mirabad | 2375 | 286 |
| Mirzo Ulugbek | 1956 | 705 |
| Olmazor | 2559 | 102 |
| Yakkasaroy | 2552 | 109 |
| Yashnobod | 1845 | 816 |
| Yunusobod | 2510 | 151 |

> *Limitation Note*: Peripheral districts with `< 50` total listings (`Yangihayot`, `Olmazor`, `Uchtepa`) are too small for standalone district-holdout claims and are evaluated via subgroup error analysis instead.

---

## 4. Final Test Set Protection Protocol
- `data/processed/test.parquet` is **strictly locked** during Phase 7 (Baselines), Phase 8 (Advanced Models), and Phase 9 (Hyperparameter Optimization).
- All model selection, feature engineering decisions, and Optuna/CV tuning use `train.parquet`, 5-fold `StratifiedGroupKFold` CV inside `train.parquet`, and `val.parquet`.
- `test.parquet` is evaluated in Phase 10 for unbiased generalization reporting.
