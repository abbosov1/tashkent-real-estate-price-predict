# External apartment asking-price market context — 2026-12-27

## Reproducible source and scope

UyScan, [uyscan.uz](https://www.uyscan.uz/en/data/), apartment asking prices as of **2026-12-06 08:04:20 (Asia/Tashkent)**, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Publisher CSV](https://www.uyscan.uz/open-data/uyscan-districts-latest.csv) · [field description and license](https://uyscan.uz/open-data/README.txt). The source's same-domain redirect returned HTTP 200 with CSV content. Exact original aggregate-byte SHA-256: `068b88d334ca9e5e4f7965fc1cc28b03db9e34c8ee86878736a511de3afb8570`. The downloaded snapshot contained 180 aggregate rows, 16 documented fields, no individual listings/contacts, and one date. The source overwrites this URL; later downloads may differ and must never be described as this historical snapshot.

The source's city/all rooms/all markets cell reports **29,968** deduplicated active apartment listings, $92,000 median asking price, $1,458/m² median, 65 m² median area. This is the publisher's aggregate inventory count, **not 29,968 additional training records**. The source has 11 district slices and the local historical dataset 12; Yangihayot was not covered by the external source. The city cell is excluded from comparisons. No source listings were fetched individually, no raw data is added to the repository, and no historical/private rows or property IDs are published.

Local historical `v1.1.0` dataset build date is 2026-12-06; the external snapshot has date difference zero. Both are **21 days old on 2026-12-27** and this is not a current market update. Publication dates of individual historic records are partly missing; a same-day dataset build does not establish same-day listings. The external source reports active OLX and Uybor apartment offers; the historical project used Realt24 and Etagi. Cross-portal overlap is possible and duplicate algorithms and source selection differ.

## Comparison and support gate

The offline script reads only six required fields from historical `train.parquet` and `val.parquet` (never locked test or the fresh private 65-apartment and seven-house snapshots). No training, model inference, model selection or claim of accuracy gain occurs. Apartments only, all market types, matching 11 district names and all-room/1/2/3/4+ room slices. Apply common publisher numeric bounds to local data (area ≥15 m², total USD ≥8,000, USD/m² within 400–15,000). Calculate a stock median for each historical property group and then its cell median, not one observation per relisted copy. The source's duplicate-removal scheme may differ.

Report medians only if at least 20 local property groups and 30 external listings support the cell. These thresholds are descriptive gates, not statistical confidence guarantees. Local train and validation groups must be disjoint. All-room and room-specific cells overlap; never sum row counts or interpret them as a count of independent properties. Exclude market-specific subgroups so different new/resale classifiers do not contaminate the comparison.

| Historical partition | Matched district-room candidates | Compared | Below support or missing medians | All-room districts compared |
|---|---:|---:|---:|---:|
| Train | 55 | 31 | 24 | 11 |
| Validation | 55 | 9 | 46 | 4 |

### Selected all-room matched cells

Local n is historical property groups; external n is publisher-deduplicated active listings. Relative difference = 100 × (historical / external − 1); positive means the historical sample median is higher. USD/m² differences use the median of individual USD/m² values (not median price divided by median size).

| Partition | District | Local n | External n | Local median USD | External median USD | Asking USD difference | USD/m² difference |
|---|---|---:|---:|---:|---:|---:|---:|
| Train | Bektemir | 160 | 446 | 69,274 | 58,995 | +17.42% | +13.96% |
| Train | Mirabad | 187 | 2,481 | 115,574 | 130,000 | −11.10% | −11.94% |
| Train | Mirzo Ulugbek | 460 | 5,460 | 95,000 | 97,000 | −2.06% | +9.29% |
| Train | Olmazor | 67 | 1,752 | 88,500 | 84,000 | +5.36% | +17.83% |
| Validation | Bektemir | 35 | 446 | 80,301.50 | 58,995 | +36.12% | +13.44% |
| Validation | Mirabad | 39 | 2,481 | 98,000 | 130,000 | −24.62% | −9.31% |
| Validation | Mirzo Ulugbek | 101 | 5,460 | 98,000 | 97,000 | +1.03% | +4.78% |
| Validation | Yashnobod | 116 | 3,616 | 78,000 | 78,941 | −1.19% | +13.87% |

Largest absolute compared train USD/m² differences: Mirabad 2 rooms −18.00% (86 groups, 843 external), Bektemir 2 rooms +17.92% (49, 203), Olmazor all rooms +17.83% (67, 1,752). Validation: Yashnobod 1 room +19.64% (35, 610), Yashnobod all +13.87% (116, 3,616), Bektemir all +13.44% (35, 446).

## Interpretation

The historical local training stock differs materially from this broader same-date apartment market snapshot in several cells. This is a concrete source/sampling coverage problem worth investigating, not evidence of individual model error, time drift, or certified closing values. The large +36.12% total asking-price median difference in Bektemir validation with only 35 groups is particularly sensitive to sample composition. Missing validation strata and Yangihayot remain gaps; collecting more lawfully licensed individual records and later, separate dated validation is the priority. The benchmark may be reused as a dated market context panel, never as a synthetic target-label generator. Houses remain excluded: no land-lot schema or sufficiently validated house model. No changes to existing weights, train/validation/test partitions, or Hugging Face deployment.

## Run offline

Supply the exact original CSV using the publisher attribution above; it is retained privately, not duplicated here. The command refuses a mismatched SHA-256, mismatched snapshot date, unknown CSV fields, ambiguous or duplicate strata, overlapping local group IDs, and existing output file. It writes aggregate JSON only.

```bash
python -m scripts.compare_uyscan_market_context \
  --train data/processed/train.parquet \
  --validation data/processed/val.parquet \
  --uyscan /path/to/uyscan_20261206.csv \
  --source-date 2026-12-06 \
  --source-sha256 068b88d334ca9e5e4f7965fc1cc28b03db9e34c8ee86878736a511de3afb8570 \
  --historical-snapshot-date 2026-12-06 \
  --output /path/to/new/market_comparison.json

python -m unittest discover -s tests -p test_uyscan_market_context.py
```

Actual historical benchmark executed successfully with the original publisher byte hash and historical train/validation partitions. Three synthetic-fixture software tests (not a real-property dataset) cover grouping, medians, small-cell suppression, missing medians, mismatched date/timestamp, malformed fields, duplicate keys, conflicting geography and overlapping train/validation groups.
