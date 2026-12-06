# Data Splitting & Final Test Protection Report

- **Generated At**: `2026-12-06T12:19:37.299618+00:00`
- **Deterministic Random Seed**: `42`
- **Zero Duplicate-Group Leakage Verified**: `True`

## 1. Primary Evaluation Split (Group-Aware + District-Stratified)

Real estate portals contain relisted and multi-agency near-duplicate apartments. Using naive `train_test_split` would place near-identical units into both training and test sets, artificially inflating $R^2$ and deflating MAE. We therefore partition using `StratifiedGroupKFold` (`groups=property_group_id`, `y=district`):

| Partition | Rows | Share | Unique Property Clusters | Districts Present | Median Price (USD) | Mean Price (USD) | SHA-256 |
|---|---:|---:|---:|---:|---:|---:|---|
| **Train** | 1394 | 69.87% | 1236 | 12 | $89,607 | $109,906 | `e3e99776bb3d...` |
| **Validation** | 300 | 15.04% | 264 | 12 | $90,235 | $112,976 | `2bad5fefa0fd...` |
| **Locked Test** | 301 | 15.09% | 265 | 12 | $89,685 | $109,301 | `c3b24907529d...` |

### District Balance Across Primary Splits

| District | Train | Validation | Locked Test |
|---|---:|---:|---:|
| Bektemir | 96 | 21 | 20 |
| Chilonzor | 55 | 12 | 12 |
| Mirabad | 201 | 44 | 42 |
| Mirzo Ulugbek | 314 | 68 | 67 |
| Olmazor | 27 | 4 | 5 |
| Sergeli | 37 | 9 | 9 |
| Shayxontohur | 33 | 8 | 8 |
| Uchtepa | 26 | 6 | 5 |
| Yakkasaroy | 86 | 18 | 19 |
| Yangihayot | 18 | 3 | 6 |
| Yashnobod | 389 | 83 | 84 |
| Yunusobod | 112 | 24 | 24 |

---

## 2. Temporal Split Strategy (`Realt24` Timestamped Subset)
- Because `Tashkent Etagi` catalog pages do not expose publication timestamps (`published_at = null`), whereas `Realt24.uz` provides exact UTC `publishedAt` timestamps (`n = 531`), we persist a dedicated chronological split (`temporal_train.parquet`: `372`, `temporal_val.parquet`: `78`, `temporal_test.parquet`: `81`) ordered by earliest group publication timestamp to audit forward-in-time stability without fabricating timestamps for Etagi records.

---

## 3. Geographic Generalization Holdout (`Leave-One-District-Out`)
To test how spatial coordinate features (`latitude`, `longitude`, radial distance to center) generalize to unseen administrative districts where sample sizes (`>= 100` rows in Train+Val) permit meaningful evaluation:

| Held-Out District | In-Sample Train Rows | Held-Out District Rows |
|---|---:|---:|
| Bektemir | 1577 | 117 |
| Mirabad | 1449 | 245 |
| Mirzo Ulugbek | 1312 | 382 |
| Yakkasaroy | 1590 | 104 |
| Yashnobod | 1222 | 472 |
| Yunusobod | 1558 | 136 |

> *Limitation Note*: Peripheral districts with `< 50` total listings (`Yangihayot`, `Olmazor`, `Uchtepa`) are too small for standalone district-holdout claims and are evaluated via subgroup error analysis instead.

---

## 4. Final Test Set Protection Protocol
- `data/processed/test.parquet` is **strictly locked** during Phase 7 (Baselines), Phase 8 (Advanced Models), and Phase 9 (Hyperparameter Optimization).
- All model selection, feature engineering decisions, and Optuna/CV tuning use `train.parquet`, 5-fold `StratifiedGroupKFold` CV inside `train.parquet`, and `val.parquet`.
- `test.parquet` is evaluated in Phase 10 for unbiased generalization reporting.
