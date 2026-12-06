# Phase 02 Report

## 1. Phase objective
Build a modular, polite, rate-limited, resumable, and PII-sanitizing data collection pipeline targeting 1,000–3,000 genuine residential property listings in Tashkent from legally approved public sources, preserving raw snapshots separately from normalized Parquet records.

## 2. Tasks completed
- Implemented `src/data_collection/base_collector.py` with inter-request rate limiting (`1.0–1.15s`), transient network/DNS retry with exponential backoff, immediate halt on `HTTP 401/403/429`, and resumable JSON checkpointing.
- Implemented `src/data_collection/fx_rates.py` fetching and caching the official Central Bank of Uzbekistan USD/UZS rate (`12,084.47 UZS`, `05.12.2026`).
- Implemented `source_realt24.py`, `source_etagi.py`, `parser.py`, `normalizer.py`, `validators.py`, `deduplicator.py`, `pipeline.py`, and CLI `scripts/run_collection.py`.
- Executed live collection retrieving `2,274` raw records (`624` from `Realt24.uz` and `1,650` from `Tashkent Etagi`), stripping all seller phone/user identifiers in memory prior to disk persistence, and validating `2,160` Tashkent residential listings across all 12 districts.

## 3. Files created
- `src/data_collection/{base_collector.py,fx_rates.py,normalizer.py,parser.py,validators.py,deduplicator.py,source_realt24.py,source_etagi.py,pipeline.py}`
- `scripts/run_collection.py`
- `data/external/cbu_usd_uzs_rate.json`
- `data/raw/{realt24_raw.jsonl,realt24_checkpoint.json,etagi_raw.jsonl,etagi_checkpoint.json}`
- `data/interim/{collected_listings.parquet,collection_rejected_listings.parquet}`
- `data/reports/collection_summary.json`
- `tests/test_phase02_collection.py`
- `reports/phase_reports/PHASE_02_REPORT.md` and `docs/phase_reports/PHASE_02_REPORT.md`

## 4. Files modified
- `DEVELOPMENT_ROADMAP.md`
- `PROJECT_STATUS.md`
- `CHANGELOG.md`

## 5. Data collected or processed
- **Total raw records retrieved**: `2,274` (`realt24`: `624`, `etagi`: `1,650`)
- **Valid Tashkent residential records**: `2,160` (`etagi`: `1,608`, `realt24`: `552`)
- **Rejected at collection gate**: `114` (`76` non-Tashkent/missing district, `29` `floor > total_floors`, `4` missing/nonpositive price, `4` implausible area, `1` implausible price)
- **Output Parquet SHA-256**: `32ae193e2f5eaee539ad5deaca184d99127d8c2c6c9e62e67107a32cc9af5530`

## 6. Tests executed
- **Test command**: `.venv/bin/ruff check src scripts tests && .venv/bin/mypy src scripts tests && .venv/bin/pytest -v tests/test_phase02_collection.py`
- **Total tests**: 8 (Phase 2 suite; 16 cumulative)
- **Passed tests**: 8
- **Failed tests**: 0
- **Skipped tests**: 0
- **Actual test output summary**:
  - `ruff`: `All checks passed!`
  - `mypy`: `Success: no issues found in 24 source files`
  - `pytest`: `8 passed in 1.71s`

## 7. Quality verification
- Verified all 12 official Tashkent districts are present in `collected_listings.parquet`.
- Verified missing values (`rooms`: 47, `floor`: 68, `total_floors`: 77, `published_at`: 1,608) are stored as genuine `NA`/`null` using pandas nullable `Int64`/object types and never coerced to zero.
- Verified zero personal phone numbers or user objects exist in persisted datasets.

## 8. Problems discovered
1. Initial `mypy` run flagged `dict | None` union narrowing on nested JSON access in `parser.py`.
2. Direct `python scripts/run_collection.py` invocation lacked project root on `sys.path` prior to editable package installation.

## 9. Problems resolved
1. Added typed `_as_dict()` helper in `parser.py`; `mypy` passed with zero errors.
2. Installed the project package in editable mode (`uv pip install --no-deps -e .`) inside `.venv`.

## 10. Remaining limitations
- Cross-platform near-duplicates and subtle price-per-sqm anomalies require Phase 3 multi-stage spatial/field cleaning and `property_group_id` clustering.

## 11. Git information
- **Current branch**: `main`
- **HEAD commit**: `dd248de`
- **Working tree status**: Clean for Phase 2 files (Phase 3 cleaner files staged next).

## 12. Final phase status
PASSED
