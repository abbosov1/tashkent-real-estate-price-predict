# Project Status — Tashkent Real Estate Price Prediction

- **Last Updated**: 2026-12-06
- **Current Phase**: COMPLETE (`v1.1.0 — Expanded Dataset + Multilingual UZ/RU/EN PropTech UI`)
- **Current Task**: All 19 phases + dataset expansion + 3-language UI upgrade completed, verified, and live
- **Completed Phases**: Phase 0 through Phase 18 (`19 / 19 PASSED`)
- **Blocked Phases**: None
- **Current Dataset Size**: `3,742` raw retrieved (`3,118` Tashkent Etagi + `624` Realt24.uz) -> `3,447` schema-valid -> **`3,133` cleaned Tashkent residential properties** (`2,632` unique `property_group_id` clusters across all `12` Tashkent districts; `2,192` Train / `469` Val / `472` Locked Test)
- **Current Dataset Quality**: Schema-validated, PII-scrubbed in memory, zero target/group split leakage (`SHA-256: ffbd3af887da4cd802766475eba56cb823c6177399311f4bb598692a4bd96fcb`)
- **Current Best Model**: **`CatBoost Regressor (Tuned, v1.1.0)`** (`iterations=697, lr=0.0722, depth=7, l2_leaf_reg=7.29, subsample=0.705, random_strength=2.765` on `log1p(price_usd)`)
- **Latest Validation Metrics (`n = 469`)**: MAE **`$14,256.07`**, RMSE `$46,895.26`, $R^2 =$ **`0.7607`**, MedAE **`$5,358.87`**, MAPE **`9.96%`**, MdAPE **`6.36%`**, Within ±15%: **`77.40%`**, Within ±20%: **`85.71%`**
- **Latest Locked Test Metrics (`n = 472`)**: MAE **`$20,329.03`**, RMSE `$77,822.01`, $R^2 =$ **`0.6329`**, MedAE **`$6,097.26`**, MAPE **`12.18%`**, MdAPE **`7.28%`**, Within ±15%: **`76.69%`**, Within ±20%: **`84.11%`** | Conformal Coverage: **`77.33%`** (`80%` nominal, median width `$21,731`) & **`88.98%`** (`90%` nominal, median width `$30,790`)
- **API Status**: `PASSED & LIVE` on `:8000` (`backend/app/main.py`)
- **Frontend Status**: `PASSED & LIVE` on `:8501` — 5-page PropTech UI supporting **O'zbekcha (`uz`), Русский (`ru`), and English (`en`)**, interactive OpenStreetMap Tashkent maps, 1-click presets, and district benchmark deltas
- **Deployment Status**: `READY` — Non-root `Dockerfile`, `.dockerignore`, `scripts/start_production.sh`, and `docs/DEPLOYMENT.md` verified locally
- **Known Limitations**:
  - `Joymee.uz` (ToS Clause 14.1.з) and `Ayvon.uz` (ToS Section 5 zero-tolerance anti-parsing/bot rule) prohibit unconsented automated collection and were strictly respected rather than bypassed.
  - Trained on public asking prices (`3–8%` typical negotiation spread) and omits detached-house land acreage (`сотки`).
- **Next Action**: Live application running at `http://localhost:8501` and `http://127.0.0.1:8000/docs`.
