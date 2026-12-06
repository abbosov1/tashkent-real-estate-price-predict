# Project Status — Tashkent Real Estate Price Prediction

- **Last Updated**: 2026-12-06
- **Current Phase**: Phase 7 — Baseline Machine Learning Model (`IN_PROGRESS`)
- **Current Task**: Training Mean Dummy, Median Dummy, Linear Regression, and Log-Target Ridge Scikit-learn Pipelines on `train.parquet` (`n=1,394`) and evaluating on `val.parquet` (`n=300`)
- **Completed Phases**: Phase 0–Phase 6 (`PASSED`)
- **Blocked Phases**: None
- **Current Dataset Size**: `1,995` modeling records (`train`: 1,394, `val`: 300, `locked test`: 301; zero duplicate-group overlap across partitions)
- **Current Dataset Quality**: Leakage-audited & split-verified (`split_manifest.json`)
- **Current Best Model**: Training Phase 7 baselines
- **Latest Validation Metrics**: Computing in Phase 7
- **Latest Test Metrics**: Locked until Phase 10
- **API Status**: Not yet built (Scheduled for Phase 14)
- **Frontend Status**: Not yet built (Scheduled for Phase 15)
- **Deployment Status**: Not yet configured (Scheduled for Phase 17)
- **Known Limitations**:
  - Peripheral districts (`Yangihayot`, `Olmazor`, `Uchtepa`) have `< 50` total listings; standalone LODO geographic holdout is restricted to the 6 districts with `>= 100` Train+Val listings.
- **Next Action**: Run `scripts/run_baselines.py` & `03_baseline_models.ipynb`, verify Phase 7 tests, and proceed to Phase 8 (Advanced Models).
