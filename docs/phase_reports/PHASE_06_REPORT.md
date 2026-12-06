# Phase 06 Report

## 1. Phase objective
Design and execute a realistic, leakage-free evaluation strategy isolating duplicate/relisted property clusters (`property_group_id`), preserving chronological temporal splits where timestamps exist, supporting geographic holdout diagnostics, and protecting the final test partition.

## 2. Tasks completed
- Implemented `src/data/splitter.py` and `scripts/run_splitter.py`.
- Created primary 70/15/15 partitions (`train.parquet`: 1,394 rows; `val.parquet`: 300 rows; `test.parquet`: 301 rows) via 20-fold `StratifiedGroupKFold` grouped by `property_group_id` and stratified by `district`.
- Created chronological temporal splits (`temporal_train.parquet`: 372; `temporal_val.parquet`: 78; `temporal_test.parquet`: 81) on the `Realt24.uz` subset carrying verified `published_at` timestamps.
- Implemented `get_geographic_holdout_splits` for districts with `>= 100` Train+Val rows (`Bektemir`, `Mirabad`, `Mirzo Ulugbek`, `Yakkasaroy`, `Yashnobod`, `Yunusobod`) and `get_group_cv_splits` for 5-fold CV inside `train.parquet`.
- Authored `reports/data_split_report.md` and `data/reports/split_manifest.json`.

## 3. Files created
- `src/data/splitter.py`
- `scripts/run_splitter.py`
- `data/processed/{train.parquet,val.parquet,test.parquet,temporal_train.parquet,temporal_val.parquet,temporal_test.parquet}`
- `data/reports/split_manifest.json`
- `reports/data_split_report.md`
- `tests/test_phase06_splitter.py`
- `reports/phase_reports/PHASE_06_REPORT.md` and `docs/phase_reports/PHASE_06_REPORT.md`

## 4. Files modified
- `DEVELOPMENT_ROADMAP.md`
- `PROJECT_STATUS.md`
- `CHANGELOG.md`

## 5. Data collected or processed
- Partitioned `1,995` modeling records (`1,765` unique property clusters) with `0` overlapping groups across Train, Validation, and Locked Test, and all `12` Tashkent districts represented in every split.

## 6. Tests executed
- **Test command**: `.venv/bin/pytest -v tests/test_phase06_splitter.py`
- **Total tests**: 3 (Phase 6 suite; 26 cumulative)
- **Passed tests**: 3
- **Failed tests**: 0
- **Skipped tests**: 0
- **Actual test output summary**: `3 passed in 10.78s`.

## 7. Quality verification
- Verified `set(train.property_group_id)`, `set(val.property_group_id)`, and `set(test.property_group_id)` are pairwise disjoint.
- Verified deterministic reproducibility across repeated calls with `seed=42`.
- Verified non-overlapping chronological group boundaries across temporal train/val/test partitions.

## 8. Problems discovered
- None during Phase 6 execution.

## 9. Problems resolved
- N/A.

## 10. Remaining limitations
- `Tashkent Etagi` rows lack publication timestamps, restricting chronological evaluation to the `n=531` `Realt24.uz` subset; peripheral districts with `< 50` listings are too small for standalone LODO holdout claims.

## 11. Git information
- **Current branch**: `main`
- **HEAD commit**: `4735a52` (prior to Phase 6 commit)
- **Working tree status**: Clean for Phase 6 commit.

## 12. Final phase status
PASSED
