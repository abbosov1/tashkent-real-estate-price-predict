# Tashkent Real Estate Price Prediction

End-to-End Machine Learning System for Residential Property Valuation, Spatial Analytics, Conformal Uncertainty Calibration, and TreeSHAP Explainability in Tashkent, Uzbekistan.

---

## 1. Project Overview
**Tashkent Real Estate Price Prediction** is a reproducible, end-to-end Machine Learning engineering portfolio project covering legal data source auditing, rate-limited resumable collection, spatial deduplication, exploratory data analysis, leakage-safe feature engineering, group-stratified model selection, Optuna hyperparameter optimization, locally-adaptive split conformal prediction intervals, exact TreeSHAP explainability, a FastAPI REST backend, and a 5-page Streamlit web application.

## 2. Problem Statement
Predict the residential market asking price (`price_usd` and `price_uzs`) of unseen apartments across all 12 administrative districts of Tashkent using strictly prediction-time-available attributes (`area`, `rooms`, `district`, `floor`, `total_floors`, `building_type`, `property_type`, `condition`, and optional `latitude`/`longitude`), while quantifying prediction uncertainty and explaining individual property drivers.

**Current serving scope:** the v1.1.0 API and local Streamlit UI abstain for houses/townhouses (land-lot area and type-specific validation unavailable). Their historical data remains in the research dataset.

## 3. Business Motivation
Real estate listings in Uzbekistan span fragmented portals, mix USD (`у.е.`) and UZS (`сум`) pricing, include duplicate multi-agency relistings, and exhibit steep neighborhood and renovation price gradients. Buyers, sellers, and property analysts benefit from an objective benchmark that provides not just a single number, but calibrated 80%/90% price ranges and transparent factor attributions.

## 4. Dataset Sources
Prior to writing collection code, 9 Uzbek real estate portals and 1 government monetary API were audited for `robots.txt`, anti-bot gates, and verbatim Terms of Service ([docs/DATA_SOURCE_RESEARCH.md](./docs/DATA_SOURCE_RESEARCH.md)):
- **Approved Primary Sources**:
  1. **[Realt24.uz](https://realt24.uz/)** (`Allow: /listing`, `Allow: /*?page=*$`, explicit reproduction-with-link license) — `624` raw / `531` cleaned Tashkent listings with exact UTC publication timestamps.
  2. **[Tashkent Etagi](https://tashkent.etagi.com/)** (public SSR `/realty/` & `/realty_out/` catalogs permitted with hyperlink attribution) — `3,118` raw / `2,602` cleaned Tashkent listings with structured renovation tiers.
  3. **[Central Bank of Uzbekistan (CBU)](https://cbu.uz/ru/arkhiv-kursov-valyut/json/USD/)** — official daily USD/UZS reference rate (`1 USD = 12,084.47 UZS`, `05.12.2026`).
- **Excluded Sources**: `OLX.uz` (`HTTP 403`), `Uybor.uz` (Rules Clause 1.4.1 scraping ban), `Joymee.uz` (User Agreement Clause 14.1.з consent requirement), `Ayvon.uz` (Terms Section 5 zero-tolerance anti-parsing/bot ban), `Urbo.uz` (`robots.txt` AI training ban), `Uysot.uz` (`HTTP 429`), `Domtut.uz`, and `Immo.uz`.

## 5. Data Collection Methodology
Implemented in [`src/data_collection/`](./src/data_collection) ([docs/DATA_COLLECTION.md](./docs/DATA_COLLECTION.md)):
- Polite rate limiting (`>= 1.0–1.05s` request intervals), exponential retry backoff, immediate halt on `HTTP 401/403/429`, and resumable JSON checkpoints.
- **Zero PII Storage**: Seller phone numbers, user objects, and free-text phone digits are stripped **in memory** prior to writing raw JSONL snapshots.
- **Funnel**: `3,742` raw retrieved $\rightarrow$ `3,447` schema-valid Tashkent records (`data/interim/collected_listings.parquet`).

## 6. Data Cleaning Process
Implemented in [`src/data/cleaner.py`](./src/data/cleaner.py) ([reports/data_quality_report.md](./reports/data_quality_report.md)):
- **Two-Stage Deduplication & Connected-Component Grouping**: Removed `305` identical `<35m` GPS + `<0.5 m²` + `<1.5%` price duplicate listings while grouping `501` near-duplicate/relisted units into `2,632` unique `property_group_id` clusters without merging distinct apartments in the same building.
- **Domain Validation & Luxury Preservation**: Removed `9` clear price/rate/area data-entry errors, verified `1 <= floor <= total_floors`, retained `233` legitimate upper-tier/luxury properties above the `1.5 × IQR` fence (`$195,836`), and preserved numeric missingness as nullable `Int64` `<NA>` so imputers fit strictly on training folds (`3,133` final rows).

## 7. Exploratory Analysis
Executed in [`notebooks/01_exploratory_data_analysis.ipynb`](./notebooks/01_exploratory_data_analysis.ipynb) and [`reports/eda_report.md`](./reports/eda_report.md):
- **Market Center**: Median asking price **`$89,870`** (mean **`$110,276`**), median area **`64.0 m²`**, median **`$1,471.70 / m²`**.
- **District Gradient**: Highest median `$/m²` in **`Yakkasaroy` (`$1,812.50/m²`)**, **`Mirabad` (`$1,666.67/m²`)**, and **`Shayxontohur` (`$1,564.36/m²`)**; most affordable in **`Yangihayot` (`$1,036.04/m²`)** and **`Sergeli` (`$1,068.97/m²`)**.

![Geographic Price Distribution](./reports/figures/eda/10_geographic_price_map.png)
![District Price Comparison](./reports/figures/eda/04_district_price_comparison.png)

## 8. Feature Engineering
Implemented in [`src/features/engineering.py`](./src/features/engineering.py) (`TashkentFeatureEngineer`, fit strictly on training folds):
- Generates **27 leakage-free features**: `log_area`, `area_per_room`, `floor_ratio`, `floors_remaining_above`, `is_first_floor`, `is_top_floor`, `is_high_rise`, Haversine radial distance (`dist_to_center_km`) and directional `sin`/`cos` bearing from Amir Temur Square, `area_vs_district_median`, training-only district coordinate centroid fallback, missingness indicators, and `district_x_btype` / `btype_x_condition` interactions.
- Derived target variables (`price_per_sqm`, `price_uzs`) and portal identifiers are strictly excluded ([reports/leakage_audit_report.md](./reports/leakage_audit_report.md)).

## 9. Data Splitting Strategy
Implemented in [`src/data/splitter.py`](./src/data/splitter.py) ([reports/data_split_report.md](./reports/data_split_report.md)):
- **Primary Split**: 20-fold `StratifiedGroupKFold` (`groups=property_group_id`, `y=district`) into **Train (`2,192` rows / `1,846` clusters)**, **Validation (`469` rows / `392` clusters)**, and **Locked Test (`472` rows / `394` clusters)** with **zero group overlap** and all 12 districts balanced in every split.
- **Additional Splits**: Chronological temporal split on timestamped `Realt24` listings (`n=531`) and Leave-One-District-Out geographic holdouts across major districts.

## 10. Models Compared & 11. Evaluation Metrics

| Model | Phase | Val MAE (USD) | Val MedAE | Val MAPE | Val ±15% | Locked Test MAE | Locked Test MedAE | Locked Test MAPE | Locked Test ±15% |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `Mean Dummy Regressor` | 7 | $45,659 | $35,461 | 45.54% | 22.2% | $54,335 | $37,500 | 53.91% | 19.9% |
| `Median Dummy Regressor` | 7 | $39,332 | $20,500 | 30.92% | 30.5% | $49,374 | $25,705 | 38.72% | 23.9% |
| `Log-Target Ridge Regression` | 7 | $24,203 | $9,720 | 16.71% | 59.3% | $28,884 | $10,752 | 19.06% | 57.2% |
| `Linear Regression` | 7 | $23,359 | $13,824 | 19.57% | 49.7% | $26,588 | $11,776 | 21.00% | 54.5% |
| `XGBoost Regressor (Tuned)` | 9 | $16,144 | $5,640 | 10.91% | 75.7% | — | — | — | — |
| `Random Forest Regressor` | 8 | $15,957 | $5,416 | 10.99% | 73.1% | — | — | — | — |
| `HistGradientBoosting (Tuned)` | 9 | $15,533 | $5,604 | 10.38% | 77.6% | — | — | — | — |
| **`CatBoost Regressor (Tuned v1.1.0)`** | **9 / 10** | **$14,256** | **$5,359** | **9.96%** | **77.4%** | **$20,329** | **$6,097** | **12.18%** | **76.7%** |

## 12. Best Model Selection
**`CatBoost Regressor (Tuned, v1.1.0)`** (`iterations=697, lr=0.0722, depth=7, l2_leaf_reg=7.29, subsample=0.705, random_strength=2.765` on `log1p(price_usd)`) achieved **Validation MAE `$14,256.07`**, **$R^2 = 0.7607$**, and **MAPE `9.96%`** (`n=469`), and generalized to the untouched locked test set (`n=472`) with **MAE `$20,329.03`**, **$R^2 = 0.6329$**, **MedAE `$6,097.26`**, **MAPE `12.18%`**, **MdAPE `7.28%`**, **`76.69%` within `±15%`**, and **`84.11%` within `±20%`**.

![Model Comparison](./reports/figures/advanced/01_model_comparison_mae_r2.png)

## 13. Model Explainability
Implemented in [`src/models/explainability.py`](./src/models/explainability.py) ([reports/model_explainability.md](./reports/model_explainability.md)):
- Floorplate `area` (`+$20,124` Val MAE when permuted), spatial coordinates (`longitude` `+$5,485`, `latitude` `+$4,573`, `dist_to_center_km`), `rooms` (`+$3,292`), `total_floors` (`+$1,413`), and `condition` (`+$594`) lead predictive importance. All reports explicitly distinguish predictive association from causal effect.

![SHAP Summary Plot](./reports/figures/explainability/02_shap_summary_beeswarm.png)

## 14. Prediction Uncertainty
Implemented in [`src/models/uncertainty.py`](./src/models/uncertainty.py) ([reports/uncertainty_report.md](./reports/uncertainty_report.md)):
- **Historical CatBoost v1.1.0 intervals:** the nominal 80% and 90% intervals covered **365/472 (77.33%)** and **420/472 (88.98%)** listings respectively in the historical group-disjoint test mixture (apartments, houses and townhouses were eligible for research); median widths were `$21,731` and `$30,790`. The local API additionally reports qualitative $k$-NN density and completeness reliability tiers.
- The default browser Ridge is a different estimator with its own intervals. On the previously inspected 51-listing compatible newer apartment subset, the nominal 80%/90% intervals covered 25/51 and 33/51 for Ridge, versus 38/51 and 41/51 for CatBoost. Neither achieved its nominal targets there ([comparison](./BROWSER-CATBOOST-20261228.md)).
- These are historical asking-price results, not individual confidence percentages or guarantees for apartments today. The original calibration data also contributed to champion selection. See [calibration protocol, artifact provenance, and the independent evaluation gate](./docs/MODEL_METHODOLOGY.md#5-uncertainty-protocol-audit) before interpreting or updating these intervals.

![Conformal Prediction Intervals](./reports/figures/uncertainty/01_conformal_prediction_intervals.png)

## 15. API Documentation
Full endpoint reference in [docs/API_DOCUMENTATION.md](./docs/API_DOCUMENTATION.md):
- `GET /health` — Service & verified model readiness
- `GET /districts` — 12 canonical Tashkent districts
- `GET /model/info` — Model version, CBU FX rate, test metrics & calibration stats
- `POST /predict` — Single-property USD/UZS estimate, `$/m²`, 80%/90% intervals, reliability & local TreeSHAP factors
- `POST /predict/batch` — Fault-isolated batch valuation (`1..100` records)

## 16. Application Screenshots
Captured live from the running FastAPI + Streamlit stack:

![Streamlit Home Dashboard](./docs/screenshots/01_streamlit_home.png)
![Streamlit Price Predictor](./docs/screenshots/02_streamlit_predictor.png)

## 17. Installation Instructions
```bash
git clone <repository-url>
cd "Tashkent Real Estate Price Prediction"
python3.12 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install --no-deps -e .
```

## 18. Local Execution Instructions
```bash
# Option 1: Launch both FastAPI (:8000) and Streamlit (:8501) together
chmod +x scripts/start_production.sh
PYTHON_BIN=.venv/bin/python PORT=8501 ./scripts/start_production.sh

# Option 2: Run services in separate terminals
.venv/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
BACKEND_API_URL=http://127.0.0.1:8000 .venv/bin/streamlit run frontend/streamlit_app/app.py --server.port 8501

# Run automated test, lint, and type-check suite
.venv/bin/pytest -v
.venv/bin/ruff check src backend frontend scripts tests
.venv/bin/mypy src backend frontend scripts tests
```

## 19. Deployment Instructions
Production `Dockerfile` (non-root `appuser`, built-in `HEALTHCHECK`, self-contained FastAPI + Streamlit startup) and cloud hosting audit are documented in [docs/DEPLOYMENT.md](./docs/DEPLOYMENT.md):
```bash
docker build -t tashkent-re-predictor:1.0.0 .
docker run --rm -p 7860:7860 tashkent-re-predictor:1.0.0
```

## 20. Project Limitations
Documented in [docs/LIMITATIONS.md](./docs/LIMITATIONS.md):
1. Reflects public **asking prices** rather than notarized closing prices (`3–8%` negotiation spread).
2. Detached `House` records (`131` of `3,133`) lack land-plot acreage (`сотки`), causing higher upper-tail dollar RMSE (`$77,822` test RMSE vs `$6,097` test MedAE) and bounded tree extrapolation above `$400k`.
3. Peripheral districts (`Yangihayot`: 27, `Olmazor`: 36, `Uchtepa`: 37) have smaller sample counts.
4. Strictly an informational ML estimate — **not a certified appraisal**.

## 21. Future Improvements
- Collect explicit land-plot area (`сотки`), residential complex (`ЖК`) tier dictionary, and distance to nearest Tashkent Metro station entrance across all sources.
- Train a separate specialized sub-model for detached houses/land vs multi-story apartments.
- Add automated weekly scheduled collection + drift monitoring (`PSI` / conformal coverage tracking) to capture longitudinal price trends across quarters.

## Shahar bo‘yicha bahoni tekshirish

`cities.html` sahifasida 65 m² va 2 xona tanlang. Model bahosini shahardagi e’lonlarning 1 m² uchun median narxi × maydon bilan solishtiring. Shaharlar jadvali va TXT faylga test hajmi va tarixiy median xato qo‘shildi. 17 ta sotuv va 11 ta ijara bahosi uchun saqlangan formula tekshirildi.

35 tadan kam e’lon bo‘lsa baho, 10 tadan kam test misoli bo‘lsa shahar xatosi ko‘rsatilmaydi. Solishtirish joriy e’lonlarga tegishli. Yangi vaqt davri va haqiqiy bitimlar tekshirilmagan.

```bash
node --test test_estimate.mjs
```
