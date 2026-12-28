# Optional browser CatBoost · 2026-12-28

The district valuation page now offers the existing native CatBoost v1.1.0 as an optional browser estimate. Ridge remains the default and regional estimates are unchanged. This is a portable representation of the original trained champion and fitted HGB conformal spread model, not a new fit, dataset or model-accuracy claim. The optional model validates the full learned payload's parsed JSON SHA-256 before use; missing, corrupt or unsupported bundles disable the option, without relabeling Ridge results as CatBoost. Both model modes refuse house/townhouse and invalid apartment inputs.

- Point-model SHA-256: `9f5a2fed042d04acef986aace1dc3cb5796ce671543f99b66c0bb5043b72e2c7`; interval-calibrator SHA-256: `59b957d01014d12675ad46eac5e5bb9290dd1235970ceec9903af44b86d66f5c` (existing source commit `5210954d42c1762fb54908ce5290a0fc42bdc2fd`).
- `python -m scripts.export_browser_catboost` reproduces and checks the learned-only payload with CatBoost 1.2.10 and scikit-learn 1.9.1. The official CatBoost export receives a synthetic category-complete pool solely to recover category hashes; no fitting or training examples are used. The browser computes the original point and its own historically calibrated nominal 80%/90% conformal intervals via the stored spread trees. The export intentionally excludes the local k-NN training support vectors, raw listings, individual residuals, local reliability badge and TreeSHAP. Ridge factor attribution is not shown for CatBoost.
- Native-to-JavaScript parity: 372 fixed complete synthetic apartment cases max point difference $0.002251 (relative < 4.77e-9), and 120 different fixed synthetic interval cases max HGB spread difference 0, each 80%/90% endpoint difference ≤ $0.02. All 24 invalid cases rejected; finite nested intervals checked. These are portability checks, not prediction accuracy. Native synthetic reference outputs are in `tests/fixtures/browser_catboost_parity.json` and CI tests use the actual browser module. All original bundle keys/values are preserved. The model is optional, not a citywide default promotion.

## Previously observed asking-price snapshot comparison

Fixed compatible subset of an existing separately retained, already inspected 27 December 2026 Realt24 asking-price snapshot: 51 of 65 apartment listings, across seven districts, excluded 13 with unknown condition and one outside browser numeric limits before predictions. This is a descriptive comparison, not a fresh independent test or a realized-sale appraisal. Potential same-property relists remain uncertain. No private individual listings are distributed here.

| Existing model | MAE USD | MdAPE | MAPE | More accurate on individual rows |
|---|---:|---:|---:|---:|
| Browser Ridge | 49,897.90 | 21.13% | 22.53% | 21/51 |
| Local CatBoost v1.1.0 | 39,677.14 | 14.33% | 18.72% | 30/51 |

CatBoost was not better in every district: for the nine Yakkasaroy records its MAE was $18,960.70 versus Ridge $13,829.33. On this same small snapshot the Ridge nominal 80%/90% intervals covered 25/51 and 33/51; the local CatBoost intervals covered 38/51 and 41/51, with wider median widths. Both fall below nominal coverage; none of these historical percentages guarantees future coverage. Fresh time- and group-disjoint lawful property-level data is needed before replacing the default or recalibrating. Source: [Realt24](https://realt24.uz/), asking-price diagnostic only.
