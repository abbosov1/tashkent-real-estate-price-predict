# Strict chronological evaluation, Dec 27 2026

The saved 531 timestamped asking-price observations (Realt24, Dec 6 snapshot) have no group overlap, but the old validation interval starts Nov 13 while training ends Nov 27. Keeping relisting groups together by *earliest* timestamp did not ensure chronology. The new splitter chooses cutoffs by group start; it excludes entire groups that cross either cutoff, and checks actual UTC boundaries.

| Partition | Previously saved rows | Strict rows | Strict UTC date range |
|---|---:|---:|---|
| Train | 372 | 362 | Jun 9–Nov 12 |
| Validation | 78 | 78 | Nov 13–Dec 1 |
| Test | 81 | 81 | Dec 1–Dec 6 |

Ten dated records from five training groups were excluded. No listings were added, and the original parquet files and locked primary test are unchanged. This is a repair of the next evaluation run, not a retrained or deployed model. The December 22 city artifact is separate (4,670 asking-price rows: 3,324 sale, 1,346 rent), and is not combined with the 3,133-row Tashkent model dataset.

For a transparent CPU diagnostic, train a fixed-alpha (10) Ridge on log USD sale price with median numeric imputation, numeric scaling, most-frequent categorical imputation, one-hot encoding (ignore unknown). Use area, rooms, floor, total floors, coordinates, district, building type, property type and condition only. Fit exclusively on strict training rows. Compare the train median USD baseline to exp(prediction) on validation/test. No tuning on test.

| Partition | Train median baseline MAE USD | Fixed Ridge MAE USD | Ridge median absolute percentage error |
|---|---:|---:|---:|
| Strict validation | 53,851.15 | 49,641.56 | 14.57% |
| Strict test | 117,930.15 | 99,937.55 | 25.58% |

These diagnostics reveal difficult recent asking-price records; they are not a claim that existing CatBoost weights improved. No new listing provenance or genuine future test was available here.

## Data growth gate

Realt24 and Tashkent Etagi robots.txt were refreshed on Dec 27 and their previously audited public routes still appear permitted. Etagi's legal page requires hyperlink attribution; no blanket commercial/training authorization is inferred. Existing source-specific collectors should be run in a writable environment with their dependencies and a new dated snapshot, using only approved routes and source terms, rate limits and stop-on-denial restrictions. Check current permission for bulk training/redistribution explicitly where unclear. Do not use the excluded portals, call restricted APIs, or store raw seller contact information. This run had no writable collection path and lacked requests/BeautifulSoup; no collection performed. New records must be validated, grouped across snapshots by stable property identity, deduplicated, and assessed on a later held-out time window before promotion. Government residential price indices are aggregate asking-price statistics, not individual property labels: do not inflate training counts with them.

## Fixed CPU candidate comparison

On the same purged training and validation partitions, fixed Ridge (MAE $49,641.56), Random Forest (MAE $33,963.43) and HistGradientBoosting (MAE $30,793.21) were compared; HGB was selected by validation MAE alone. On the historic 81-row test, HGB MAE was $81,858.15, MdAPE 22.78%, versus train median baseline MAE $117,930.15. Run `python -m scripts.strict_temporal_benchmark` from repo root. These are actual local CPU diagnostics, not independent new-data validation or deployed model improvement; the historical test was already seen in prior reports, and no weights are saved. A genuinely newer test interval is required before promotion.

Opt-in aggregate-only collection probe: `python -m scripts.probe_realt24_increment --source-terms-confirmed` after a fresh source-terms check. It rechecks robots, fetches just the first allowed apartment catalog page through the existing collector/parser, limits screening to 20 USD listings, and prints only duplicate/candidate counts. No raw listing data or dataset mutation.
