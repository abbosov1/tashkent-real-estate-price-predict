# Project Status — Tashkent Real Estate Price Prediction

- **Last Updated**: 2026-12-06
- **Current Phase**: Phase 2 — Data Collection Pipeline (`IN_PROGRESS`)
- **Current Task**: Building modular, resumable, PII-sanitizing data collection pipeline (`src/data_collection/`) for approved sources (`Realt24.uz` and `Tashkent Etagi` + official `CBU` USD/UZS rate)
- **Completed Phases**: Phase 0 (`PASSED`), Phase 1 (`PASSED`)
- **Blocked Phases**: None
- **Current Dataset Size**: 0 listings (Collection executing in Phase 2; target 1,000–3,000 genuine Tashkent residential listings)
- **Current Dataset Quality**: Pending Phase 2 collection & Phase 3 cleaning
- **Current Best Model**: None (Modeling starts in Phase 7)
- **Latest Validation Metrics**: N/A
- **Latest Test Metrics**: N/A (Test set locked until Phase 10)
- **API Status**: Not yet built (Scheduled for Phase 14)
- **Frontend Status**: Not yet built (Scheduled for Phase 15)
- **Deployment Status**: Not yet configured (Scheduled for Phase 17)
- **Known Limitations**:
  - OLX.uz (CloudFront 403), Uybor.uz (ToS Clause 1.4.1 scraping ban), and Joymee.uz (ToS Clause 14.1.з consent requirement) were excluded based on strict legal compliance; approved sources (`Realt24.uz` and `Tashkent Etagi`) explicitly authorize reproduction/use with hyperlink attribution.
- **Next Action**: Implement `src/data_collection/` modules, execute polite resumable collection, validate records, and produce Phase 2 collection summary.
