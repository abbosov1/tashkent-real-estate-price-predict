# Phase 03 Report

## 1. Phase objective
Transform the collected listings into an audited, reproducible analytical dataset by detecting exact and near-duplicate/relisted properties, verifying USD/UZS currency conversions against the official CBU rate, validating area/floor/room/coordinate rules, profiling missingness by source and feature, and isolating data-entry errors without blindly deleting legitimate luxury properties.

## 2. Tasks completed
- Implemented `src/data/cleaner.py` and CLI `scripts/run_cleaning.py`.
- Performed two-stage exact & `<35m` GPS identical deduplication (`161` duplicates dropped to `cleaning_rejected_listings.parquet`), plus Union-Find `property_group_id` clustering (`1,765` unique property clusters across `1,995` cleaned rows, linking `230` near-duplicate/relisted items without merging distinct units).
- Validated USD/UZS conversions at `1 USD = 12,084.47 UZS` (`05.12.2026`), preserving original `price` and `currency`.
- Enforced residential domain bounds (`$8,000–$5,000,000`, `12–1,500 m²`, `$250–$8,500/m²`, `1 <= floor <= total_floors`, `<6.5 m²/room` check, and Tashkent WGS84 bounds), removing `4` clear anomalies while retaining `124` legitimate upper-tier/luxury properties above the `1.5 × IQR` fence (`$195,819`).
- Generated `data/reports/data_quality_audit.json` and `reports/data_quality_report.md` with source-stratified missingness and before/after tables.

## 3. Files created
- `src/data/cleaner.py`
- `scripts/run_cleaning.py`
- `data/interim/cleaned_listings.parquet`
- `data/interim/cleaning_rejected_listings.parquet`
- `data/reports/data_quality_audit.json`
- `reports/data_quality_report.md`
- `tests/test_phase03_cleaning.py`
- `reports/phase_reports/PHASE_03_REPORT.md` and `docs/phase_reports/PHASE_03_REPORT.md`

## 4. Files modified
- `DEVELOPMENT_ROADMAP.md`
- `PROJECT_STATUS.md`
- `CHANGELOG.md`

## 5. Data collected or processed
- **Input (`collected_listings.parquet`)**: `2,160` rows
- **Cleaned output (`cleaned_listings.parquet`)**: `1,995` rows (`1,464` Etagi, `531` Realt24), `1,765` unique `property_group_id` clusters across all `12` Tashkent districts
- **Rejected / deduplicated**: `165` rows (`161` duplicate field/spatial combos, `3` implausible `$/m²` errors, `1` `< $8,000` price anomaly)
- **Cleaned Parquet SHA-256**: `1036525dd7fa1bd7d01246cf4e09dffb56da189ae1f22f11e112ed5bf001dea7`

## 6. Tests executed
- **Test command**: `.venv/bin/ruff check src scripts tests && .venv/bin/mypy src scripts tests && .venv/bin/pytest -v tests/test_phase03_cleaning.py`
- **Total tests**: 3 (Phase 3 suite; 19 cumulative)
- **Passed tests**: 3
- **Failed tests**: 0
- **Skipped tests**: 0
- **Actual test output summary**:
  - `ruff`: `All checks passed!`
  - `mypy`: `Success: no issues found in 24 source files`
  - `pytest`: `3 passed in 1.86s`

## 7. Quality verification
- Verified zero global imputation leakage: numeric missing values (`rooms`: 2.31%, `floor`: 3.31%, `total_floors`: 3.81%) remain nullable `Int64` `<NA>` in `cleaned_listings.parquet` so imputers are fit strictly on training folds.
- Verified distinct apartments on different floors at identical building coordinates receive distinct `property_group_id` values, while relisted identical units receive the same `property_group_id`.

## 8. Problems discovered
- Agencies frequently list identical developer units multiple times at identical coordinates, floor, area, and price (`161` instances detected).

## 9. Problems resolved
- Deduplicated identical agency copies while preserving the most feature-complete record, and linked near-duplicates via `property_group_id` for leakage-safe group splitting in Phase 6.

## 10. Remaining limitations
- Renovation `condition` is `"Unknown"` in `44.82%` of `realt24` records (`11.93%` overall), whereas `etagi` has `0.0%` missing `condition`; models must treat `"Unknown"` as a first-class category without confusing source identity with property value.

## 11. Git information
- **Current branch**: `main`
- **HEAD commit**: `0cfba5f`
- **Working tree status**: Clean (committed with Phase 3 report).

## 12. Final phase status
PASSED
