# Phase 15 Report

## 1. Phase objective
Build an attractive, responsive, multi-page Streamlit web application (`Tashkent Real Estate Price Predictor`) connected to the FastAPI backend with client-side validation, graceful offline error handling, interactive Plotly charts from actual market summaries, and zero hardcoded predictions or exposed raw training rows.

## 2. Tasks completed
- Implemented `frontend/streamlit_app/api_client.py` (`RealEstateAPIClient` + `BackendClientError`), `frontend/streamlit_app/styles.py`, `frontend/streamlit_app/data_views.py`, and `frontend/streamlit_app/app.py`.
- Built all 5 required pages:
  1. **Home**: KPI summary, methodology overview, live FastAPI health badge, supported Tashkent districts table, and active model specification.
  2. **Price Predictor**: Interactive valuation studio with client-side validation (`floor <= total_floors`, area/room ratio, Tashkent coordinate bounds), live `POST /predict` execution, USD & UZS estimates, `$/m²`, Plotly 80%/90% conformal interval band, reliability badge, and local TreeSHAP factor breakdown.
  3. **Market Explorer**: Interactive Plotly district `$/m²`, total price, renovation condition, and building-type comparisons driven strictly by aggregated `eda_summary.json` (zero raw training data exposure).
  4. **Model Insights**: Champion vs baseline test metrics, permutation importance, global TreeSHAP rankings, conformal coverage audit, and explicit limitations.
  5. **About**: Mission, legal data governance & source attributions, and stack overview.
- Captured live headless Chrome screenshots (`docs/screenshots/01_streamlit_home.png` and `02_streamlit_predictor.png`).

## 3. Files created
- `frontend/streamlit_app/{__init__.py,api_client.py,styles.py,data_views.py,app.py}`
- `docs/screenshots/{01_streamlit_home.png,02_streamlit_predictor.png}`
- `tests/test_phase15_frontend.py`
- `reports/phase_reports/PHASE_15_REPORT.md` and `docs/phase_reports/PHASE_15_REPORT.md`

## 4. Files modified
- `DEVELOPMENT_ROADMAP.md`, `CHANGELOG.md`

## 5. Data collected or processed
- N/A (Presentation layer consuming FastAPI `/health`, `/districts`, `/model/info`, `/predict` and aggregated `data/reports/*.json`).

## 6. Tests executed
- **Test command**: `.venv/bin/pytest -v tests/test_phase15_frontend.py`
- **Total tests**: 3 (Phase 15 suite; 44 cumulative)
- **Passed tests**: 3
- **Failed tests**: 0
- **Skipped tests**: 0
- **Actual test output summary**: `3 passed in 13.61s` (verified all 5 pages render without exception via `streamlit.testing.v1.AppTest`, verified client validation, verified offline graceful degradation, and verified live form submission through FastAPI).

## 7. Quality verification
- Verified predictions originate exclusively from `POST /predict` on the FastAPI backend.
- Verified offline backend scenario displays clean warning states rather than crashing.
- Verified live HTTP startup and headless browser rendering.

## 8. Problems discovered
- None during Phase 15 execution.

## 9. Problems resolved
- N/A.

## 10. Remaining limitations
- Batch CSV upload UI could be added as an optional future enhancement on top of the existing `POST /predict/batch` backend endpoint.

## 11. Git information
- **Current branch**: `main`
- **HEAD commit**: `36e322f` (prior to Phase 15 commit)
- **Working tree status**: Clean for Phase 15 commit.

## 12. Final phase status
PASSED
