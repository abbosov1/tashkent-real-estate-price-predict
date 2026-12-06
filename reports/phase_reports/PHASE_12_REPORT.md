# Phase 12 Report

## 1. Phase objective
Calibrate responsible prediction uncertainty intervals and implement transparent reliability scoring without displaying unsupported confidence claims.

## 2. Tasks completed
- Implemented `CalibratedUncertaintyPredictor` in `src/models/uncertainty.py` and `scripts/run_phase12_uncertainty.py`.
- Trained an out-of-fold log-residual spread estimator on `train.parquet` (`n = 1,394`), calibrated finite-sample 80% and 90% split-conformal quantiles on held-out `val.parquet` (`n = 300`), and evaluated empirical coverage and interval widths overall, by district, and by price tier on locked `test.parquet` (`n = 301`).
- Implemented `assess_reliability` combining district training volume, input completeness, property-type variance, and standardized 5-NN Euclidean distance in `(log_area, rooms, dist_to_center_km, floor_ratio)`.
- Generated `reports/figures/uncertainty/01_conformal_prediction_intervals.png` and `reports/uncertainty_report.md`.

## 3. Files created
- `src/models/uncertainty.py`
- `scripts/run_phase12_uncertainty.py`
- `reports/figures/uncertainty/01_conformal_prediction_intervals.png`
- `data/reports/uncertainty_summary.json`
- `reports/uncertainty_report.md`
- `tests/test_phase12_uncertainty.py`
- `reports/phase_reports/PHASE_12_REPORT.md` and `docs/phase_reports/PHASE_12_REPORT.md`

## 4. Files modified
- `DEVELOPMENT_ROADMAP.md`, `CHANGELOG.md`

## 5. Data collected or processed
- Empirical locked-test calibration results (`n = 301`):
  - **80% Nominal Interval**: `82.06%` empirical coverage (median width `$28,074.69` USD)
  - **90% Nominal Interval**: `90.37%` empirical coverage (median width `$40,693.20` USD)

## 6. Tests executed
- **Test command**: `.venv/bin/pytest -v tests/test_phase12_uncertainty.py`
- **Total tests**: 1 (Phase 12 suite; 34 cumulative)
- **Passed tests**: 1
- **Failed tests**: 0
- **Skipped tests**: 0
- **Actual test output summary**: `1 passed in 0.07s`.

## 7. Quality verification
- Verified empirical test coverage matches nominal 80% and 90% targets closely without touching `test.parquet` during calibration.
- Verified explicit non-appraisal disclaimer in both `uncertainty_report.md` and `assess_reliability()` output.

## 8. Problems discovered
- None during Phase 12 execution.

## 9. Problems resolved
- N/A.

## 10. Remaining limitations
- District-conditional coverage fluctuates naturally in `< 10`-sample test districts (`Yangihayot`, `Olmazor`, `Uchtepa`), where finite-sample guarantees hold marginally rather than conditionally.

## 11. Git information
- **Current branch**: `main`
- **HEAD commit**: `7511f68` (prior to Phase 12 commit)
- **Working tree status**: Clean for Phase 12 commit.

## 12. Final phase status
PASSED
