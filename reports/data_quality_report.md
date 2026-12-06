# Data Quality Audit and Cleaning Report

- **Generated At**: `2026-12-06T12:10:22.738030+00:00`
- **Official Exchange Rate**: `1 USD = 12084.47 UZS` (Central Bank of Uzbekistan, `05.12.2026`)
- **Cleaned Dataset Checksum (`SHA-256`)**: `1036525dd7fa1bd7d01246cf4e09dffb56da189ae1f22f11e112ed5bf001dea7`

## 1. Before vs After Comparison

| Metric | Before Cleaning | After Cleaning |
|---|---:|---:|
| Total Records | 2160 | 1995 |
| Unique Property Clusters (`property_group_id`) | — | 1765 |
| Min Price (USD) | $6,000.00 | $24,000.00 |
| Median Price (USD) | $88,000.00 | $89,870.00 |
| Max Price (USD) | $2,200,000.00 | $2,200,000.00 |
| Min Area (m²) | 16.0 | 17.5 |
| Median Area (m²) | 62.5 | 64.0 |
| Max Area (m²) | 1200.0 | 1200.0 |

## 2. Duplicate & Relisted Property Audit

| Duplicate Category | Count |
|---|---:|
| `exact_id_or_url` | 0 |
| `exact_field_combo` | 161 |
| `cross_source_identical` | 0 |
| Near-duplicate / relisted cluster links (`property_group_id`) | 230 |

> Distinct units that merely have similar prices and areas are **never** merged; only exact or `<35m` GPS + `<0.5 m²` + `<1.5%` price identical listings are deduplicated, while relisted/near-identical candidates share `property_group_id` to prevent train/test split leakage.

## 3. Domain Validation & Rejected Records Summary

| Rejection Rule | Excluded Rows |
|---|---:|
| `implausible_total_sale_price_usd` | 1 |
| `implausible_price_per_sqm_error` | 3 |

- Floor numbering convention: Uzbekistan residential buildings use 1-indexed above-ground floors (`1 <= floor <= total_floors`); semi-basement (`<= 0`) and inverted (`floor > total_floors`) entries are excluded.

## 4. Missingness Audit (`Cleaned Dataset`)

| Feature | Missing / `Unknown` Count | Missing / `Unknown` % |
|---|---:|---:|
| `price_usd` | 0 | 0.0% |
| `area` | 0 | 0.0% |
| `rooms` | 46 | 2.31% |
| `district` | 0 | 0.0% |
| `floor` | 66 | 3.31% |
| `total_floors` | 76 | 3.81% |
| `building_type` | 66 | 3.31% |
| `property_type` | 0 | 0.0% |
| `condition` | 238 | 11.93% |
| `latitude` | 0 | 0.0% |
| `longitude` | 0 | 0.0% |
| `published_at` | 1464 | 73.38% |

## 5. Outlier Diagnostics & Luxury Preservation Policy

- **1.5 × IQR Upper Price Fence**: `$195,819.00` (`124` legitimate upper-tier/luxury properties retained).
- **1.5 × IQR Upper Area Fence**: `123.1 m²` (`106` large residences retained).
- **Policy**: Only clear data-entry errors (<$8k, >$5M, <$250/m², >$8,500/m², <12m², >1,500m²) were excluded; legitimate luxury apartments and houses above the 1.5*IQR fence were preserved.
