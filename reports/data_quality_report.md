# Data Quality Audit and Cleaning Report

- **Generated At**: `2026-12-06T17:02:43.921698+00:00`
- **Official Exchange Rate**: `1 USD = 12084.47 UZS` (Central Bank of Uzbekistan, `05.12.2026`)
- **Cleaned Dataset Checksum (`SHA-256`)**: `7b9b9423d133bdcbdcc606f04dd2c7bc78fdb39261de0381d9857e2d646d9e27`

## 1. Before vs After Comparison

| Metric | Before Cleaning | After Cleaning |
|---|---:|---:|
| Total Records | 3447 | 3133 |
| Unique Property Clusters (`property_group_id`) | — | 2632 |
| Min Price (USD) | $6,000.00 | $24,000.00 |
| Median Price (USD) | $87,311.00 | $89,000.00 |
| Max Price (USD) | $3,000,000.00 | $2,200,000.00 |
| Min Area (m²) | 15.0 | 17.5 |
| Median Area (m²) | 60.0 | 61.0 |
| Max Area (m²) | 2400.0 | 1200.0 |

## 2. Duplicate & Relisted Property Audit

| Duplicate Category | Count |
|---|---:|
| `exact_id_or_url` | 0 |
| `exact_field_combo` | 305 |
| `cross_source_identical` | 0 |
| Near-duplicate / relisted cluster links (`property_group_id`) | 501 |

> Distinct units that merely have similar prices and areas are **never** merged; only exact or `<35m` GPS + `<0.5 m²` + `<1.5%` price identical listings are deduplicated, while relisted/near-identical candidates share `property_group_id` to prevent train/test split leakage.

## 3. Domain Validation & Rejected Records Summary

| Rejection Rule | Excluded Rows |
|---|---:|
| `implausible_total_sale_price_usd` | 1 |
| `missing_or_implausible_area_sqm` | 1 |
| `implausible_price_per_sqm_error` | 7 |

- Floor numbering convention: Uzbekistan residential buildings use 1-indexed above-ground floors (`1 <= floor <= total_floors`); semi-basement (`<= 0`) and inverted (`floor > total_floors`) entries are excluded.

## 4. Missingness Audit (`Cleaned Dataset`)

| Feature | Missing / `Unknown` Count | Missing / `Unknown` % |
|---|---:|---:|
| `price_usd` | 0 | 0.0% |
| `area` | 0 | 0.0% |
| `rooms` | 46 | 1.47% |
| `district` | 0 | 0.0% |
| `floor` | 136 | 4.34% |
| `total_floors` | 76 | 2.43% |
| `building_type` | 136 | 4.34% |
| `property_type` | 0 | 0.0% |
| `condition` | 380 | 12.13% |
| `latitude` | 0 | 0.0% |
| `longitude` | 0 | 0.0% |
| `published_at` | 2602 | 83.05% |

## 5. Outlier Diagnostics & Luxury Preservation Policy

- **1.5 × IQR Upper Price Fence**: `$195,835.50` (`233` legitimate upper-tier/luxury properties retained).
- **1.5 × IQR Upper Area Fence**: `125.2 m²` (`167` large residences retained).
- **Policy**: Only clear data-entry errors (<$8k, >$5M, <$250/m², >$8,500/m², <12m², >1,500m²) were excluded; legitimate luxury apartments and houses above the 1.5*IQR fence were preserved.
