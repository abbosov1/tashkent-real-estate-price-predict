# Phase 04 Report

## 1. Phase objective
Analyze the cleaned Tashkent residential real estate dataset before modeling through an executed Jupyter notebook (`notebooks/01_exploratory_data_analysis.ipynb`), at least 10 visual charts, and a plain-English analytical report (`reports/eda_report.md`) documenting price, area, spatial, structural, missingness, and leakage/sampling insights.

## 2. Tasks completed
- Built `src/data/eda.py` and `scripts/build_eda_notebook.py`.
- Generated 10 figures in `reports/figures/eda/` (`01_price_histogram.png` through `10_geographic_price_map.png`).
- Executed `notebooks/01_exploratory_data_analysis.ipynb` end-to-end via `nbclient` with verified code cell outputs.
- Authored `reports/eda_report.md` and `data/reports/eda_summary.json`.
- Caught and resolved a category normalization ordering bug where Etagi `newhousesflats` strings matched `"house"` before `"flat"`, restoring exact property counts (`1,929` Apartments, `61` Houses, `5` Townhouses).

## 3. Files created
- `src/data/eda.py`
- `scripts/build_eda_notebook.py`
- `notebooks/01_exploratory_data_analysis.ipynb`
- `reports/figures/eda/01_price_histogram.png` .. `10_geographic_price_map.png`
- `data/reports/eda_summary.json`
- `reports/eda_report.md`
- `tests/test_phase04_eda.py`
- `reports/phase_reports/PHASE_04_REPORT.md` and `docs/phase_reports/PHASE_04_REPORT.md`

## 4. Files modified
- `src/data_collection/normalizer.py` and `tests/test_phase02_collection.py` (regression test for `newhousesflats`)
- Regenerated `data/interim/collected_listings.parquet` and `data/interim/cleaned_listings.parquet`
- `DEVELOPMENT_ROADMAP.md`, `PROJECT_STATUS.md`, `CHANGELOG.md`

## 5. Data collected or processed
- Analyzed `1,995` cleaned Tashkent residential properties (`1,765` unique property clusters):
  - Median price: `$89,870` USD; Mean price: `$110,276.18` USD; Median `$/m²`: `$1,471.70/m²`.
  - Highest median `$/m²` district: `Yakkasaroy` (`$1,812.50/m²`), followed by `Mirabad` (`$1,666.67/m²`) and `Shayxontohur` (`$1,564.36/m²`).
  - Lowest median `$/m²` districts: `Yangihayot` (`$1,036.04/m²`) and `Sergeli` (`$1,068.97/m²`).
  - Spearman correlation with `price_usd`: `area` (`0.7759`), `rooms` (`0.6918`).

## 6. Tests executed
- **Test command**: `.venv/bin/ruff check src scripts tests && .venv/bin/mypy src scripts tests && .venv/bin/pytest -v tests/test_phase00_environment.py tests/test_phase01_data_sources.py tests/test_phase02_collection.py tests/test_phase03_cleaning.py tests/test_phase04_eda.py`
- **Total tests**: 2 (Phase 4 suite; 21 cumulative)
- **Passed tests**: 21
- **Failed tests**: 0
- **Skipped tests**: 0
- **Actual test output summary**:
  - `ruff`: `All checks passed!`
  - `mypy`: `Success: no issues found in 33 source files`
  - `pytest`: `21 passed in 10.14s`

## 7. Quality verification
- Verified all 10 PNG chart files exist and are non-empty (`> 10 KB`).
- Verified every code cell in `01_exploratory_data_analysis.ipynb` has `execution_count != None` and non-empty outputs.
- Verified `eda_price_per_sqm` is computed solely in memory for EDA and excluded from saved datasets.

## 8. Problems discovered
- Crosstab inspection during EDA revealed Etagi's `class="newhousesflats"` matched substring `"house"` in `normalize_property_type`, inflating `House` count.

## 9. Problems resolved
- Prioritized explicit apartment tokens and word-bounded `\bhouses?\b` in `normalize_property_type`, added unit regression tests, and regenerated cleaned Parquet and EDA artifacts cleanly.

## 10. Remaining limitations
- Asking-price bias and uneven district sample densities (`27` in `Yangihayot` vs `556` in `Yashnobod`) are documented in `reports/eda_report.md` and carried into Phase 10/12 evaluation.

## 11. Git information
- **Current branch**: `main`
- **HEAD commit**: `f40065c`
- **Working tree status**: Clean for Phase 4 files.

## 12. Final phase status
PASSED
