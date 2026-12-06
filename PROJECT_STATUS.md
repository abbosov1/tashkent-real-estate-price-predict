# Project Status — Tashkent Real Estate Price Prediction

- **Last Updated**: 2026-12-06
- **Current Phase**: COMPLETE (`All 19 Phases: Phase 0 through Phase 18 PASSED`)
- **Current Task**: All development, modeling, serving, QA, deployment packaging, and portfolio documentation tasks completed and verified
- **Completed Phases**: Phase 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18 (`19 / 19 PASSED`)
- **Blocked Phases**: None
- **Current Dataset Size**: `2,274` raw retrieved -> `2,160` schema-valid -> **`1,995` cleaned Tashkent residential properties** (`1,765` unique `property_group_id` clusters across all `12` Tashkent districts)
- **Current Dataset Quality**: Schema-validated, PII-scrubbed in memory, zero target/group split leakage (`SHA-256: 8b753bf70ac2677297e16d0e38936bcf2f0f61c8f83982de07bd3b6a0f705cea`)
- **Current Best Model**: **`CatBoost Regressor (Tuned, v1.0.0)`** (`iterations=684, lr=0.0722, depth=7, l2_leaf_reg=7.29, subsample=0.705, random_strength=2.765` on `log1p(price_usd)`)
- **Latest Validation Metrics (`n = 300`)**: MAE `$21,987.32`, MedAE `$7,999.90`, MAPE `14.54%`, MdAPE `8.59%`, Within ±20%: `78.33%`
- **Latest Locked Test Metrics (`n = 301`)**: MAE **`$20,480.22`**, MedAE **`$7,342.58`**, MAPE **`13.62%`**, MdAPE **`8.28%`**, Within ±15%: **`70.43%`**, Within ±20%: **`79.73%`** | Conformal Coverage: **`82.06%`** (`80%` nominal) & **`90.37%`** (`90%` nominal)
- **API Status**: `PASSED` — FastAPI REST service (`backend/app/main.py`) verified via `TestClient` and live Uvicorn process
- **Frontend Status**: `PASSED` — 5-page Streamlit app (`frontend/streamlit_app/app.py`) verified via `AppTest` and live Chrome CDP rendering
- **Deployment Status**: `READY` — Non-root `Dockerfile`, `.dockerignore`, `scripts/start_production.sh`, and `docs/DEPLOYMENT.md` verified locally; remote cloud push awaits user OAuth credentials
- **Known Limitations**:
  - Trained on public asking prices rather than notarized closing prices (`3–8%` typical negotiation spread).
  - Detached `House` listings (`61` of `1,995`) omit land-plot acreage (`сотки`), driving upper-tail dollar RMSE (`$100,171` vs `$7,343` MedAE); flagged automatically with lower reliability scores and wider conformal intervals.
- **Next Action**: Optional user-authenticated push to GitHub / Streamlit Community Cloud / Hugging Face Spaces per `docs/DEPLOYMENT.md`.
