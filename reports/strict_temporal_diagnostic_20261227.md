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

These diagnostics reveal difficult recent asking-price records; they are not a claim that existing CatBoost weights improved. The initial diagnosis did not yet contain a new listing snapshot.

## Data growth gate

Realt24 and Tashkent Etagi robots.txt were refreshed on Dec 27 and their previously audited public routes still appear permitted. Etagi's legal page requires hyperlink attribution; no blanket commercial/training authorization is inferred. Existing source-specific collectors should be run in a writable environment with their dependencies and a new dated snapshot, using only approved routes and source terms, rate limits and stop-on-denial restrictions. Check current permission for bulk training/redistribution explicitly where unclear. Do not use the excluded portals, call restricted APIs, or store raw seller contact information. The initial diagnostic environment had no writable collection path; a subsequent bounded collection was performed in an authorized writable environment (see below). New records must be validated, grouped across snapshots by stable property identity, deduplicated, and assessed on a later held-out time window before promotion. Government residential price indices are aggregate asking-price statistics, not individual property labels: do not inflate training counts with them.

## Fixed CPU candidate comparison

On the same purged training and validation partitions, fixed Ridge (MAE $49,641.56), Random Forest (MAE $33,963.43) and HistGradientBoosting (MAE $30,793.21) were compared; HGB was selected by validation MAE alone. On the historic 81-row test, HGB MAE was $81,858.15, MdAPE 22.78%, versus train median baseline MAE $117,930.15. Run `python -m scripts.strict_temporal_benchmark` from repo root. These are actual local CPU diagnostics, not independent new-data validation or deployed model improvement; the historical test was already seen in prior reports, and no weights are saved. A genuinely newer test interval is required before promotion; the first small fresh diagnostic is reported below.

Opt-in aggregate-only collection probe: `python -m scripts.probe_realt24_increment --source-terms-confirmed` after a fresh source-terms check. It rechecks robots, fetches just the first allowed apartment catalog page through the existing collector/parser, limits screening to 20 USD listings, and prints only duplicate/candidate counts. No raw listing data or dataset mutation.

## Fresh Realt24 diagnostic, Dec 27, 2026

The public [Realt24 residential catalog](https://realt24.uz/ru/) footer authorizes reproduction/use with hyperlink attribution, and its current robots rules permit the selected catalog pagination. A bounded, opt-in incremental collector screened five permitted public pages, with at least 1.2 seconds between requests, no retries or redirections on unexpected access, and no requests to excluded portals. The existing data was preserved.

| Audit step | Count |
|---|---:|
| Screened listings | 75 |
| Valid USD sale schema | 69 |
| Already known by source ID/URL | 3 |
| Possible property relisting (quarantined) | 1 |
| Missing location/time or older publication (quarantined) | 0 |
| Fresh eligible candidate listings | 65 |
| Districts represented in fresh sample | 10 |

The historical normalized raw collection contains 3,447 rows, latest observation 2026-12-06T03:56:21.688565Z. All 65 fresh candidates passed the cross-snapshot checks; proximity and size matching are conservative heuristics, not proof of unique property identity. These are asking-price observations, not transactions; listing descriptions, contact details and exact addresses are not retained by the new collector. A separately stored private, sanitized snapshot is not included in this repository, and the official training dataset remains 3,133 cleaned rows. Do not sum these counts into the training dataset.

The validation-selected HistGradientBoosting candidate was then evaluated on these 65 genuinely newer observations without tuning on them, fitting only on strict training data. 

| Fresh diagnostic | Result |
|---|---:|
| HGB MAE | $47,213.09 |
| Train median baseline MAE | $72,401.54 |
| HGB median absolute percentage error | 21.08% |

This sample is small, geographically and temporally limited, and potentially biased toward recently visible listings. It does not establish nationwide or rental accuracy. No model weights, official dataset, or Hugging Face deployment were changed. Future incremental snapshots should remain private unless redistribution and privacy have been verified; check current terms/robots before each bounded collection and stop on denial. Collect over distinct dates and geographic segments, quarantine possible duplicates, verify labels and geography, then reserve a later untouched group-disjoint test set before considering model promotion. Capacity for substantially larger collection should be confirmed with the data provider rather than increasing automated volume without permission.

Reproducible local opt-in commands (do not overwrite existing snapshot files):

```sh
python -m scripts.collect_realt24_increment --source-terms-confirmed --pages 5 --output data/incremental/realt24_20261227.csv
python -m scripts.strict_temporal_benchmark --fresh-csv data/incremental/realt24_20261227.csv
```


## Bounded residential coverage expansion

The approved public catalog routes are apartments, houses/cottages, and townhouses; one explicitly selected category per invocation. On every run, verify current site terms yourself, then the collector checks fresh robots rules and the reproduction/attribution notice on each selected page. It stops on access restrictions, redirects, or unexpected HTTP/catalog/terms responses. Limits: one category, start page 1–60, at most 5 catalog pages, 20 screened records per page and at most 100 per invocation, with at least 1.2 seconds between requests. Do not use this to crawl repeated batches or exceed verified source permissions.

Example for a distinct house batch, after current permission is verified, using a private previously screened apartment CSV (the prior 65 candidates stay frozen and are never training inputs):

```sh
python -m scripts.collect_realt24_increment --source-terms-confirmed --category houses --start-page 1 --pages 3 --max-items 60 --previous-csv /private/realt24_apartments_20261227.csv --output /private/realt24_houses_next.csv
```

This command is a recipe, not evidence that any house records were collected. The optional previous CSV can omit listing IDs and URLs; it must retain canonical district, property type, floor area, rounded coordinates and publication time. Known previous identifiers, when available, and conservative 160m proximity/size matches (accounts for rounded prior coordinates) are excluded separately. The older historic boundary remains independent of collection in distinct categories. Exact identifiers, geo and price features are processed for screening; outputs are private and must not be committed or published. Aggregate sidecar counts include property types, district coverage, missing rooms/floor and possible relistings. Distinct eligible listing candidates are not independently verified unique properties. The existing normalizer can misclassify house titles mentioning rooms as apartments, so the selected house route requires an explicit structured house category and a building title; ambiguous and land-only titles are quarantined rather than forced into a house class.

The next dataset-growth gate is to group relistings across all authorized snapshots and time windows, reserve the original 65 apart from training, quarantine rows whose area/geography/property type cannot be trusted, and independently validate asking-price labels. A later date range must remain untouched and group-disjoint from training/validation; select any model using validation only. Report independent counts by district and property type, missingness, and baseline/model MAE and MdAPE on the same later held-out set before promoting weights. Land area is absent or unreliable in current houses and should be sourced explicitly before a separate house/land model. Larger, repeated automated collection requires confirmed permission from the source rather than raising the limits. The original locked datasets and previously saved 65 are unchanged.
