# Modeling Dataset Schema & Data Leakage Audit

- **Dataset Version**: `v1.1.0`
- **Created At**: `2026-12-06T17:03:02.639342+00:00`
- **File**: `data/processed/modeling_dataset.parquet`
- **SHA-256 Checksum**: `ffbd3af887da4cd802766475eba56cb823c6177399311f4bb598692a4bd96fcb`
- **Rows**: `3,133` (`2,632` unique `property_group_id` clusters)

## 1. Target Definition
- **Target Variable**: `price_usd` (Residential property listing price normalized to USD via official Central Bank of Uzbekistan rate `1 USD = 12,084.47 UZS` as of `05.12.2026`).
- **Range**: `$24,000.00` – `$2,200,000.00` (Median: `$89,000.00`).

## 2. Prediction-Time Feature Contract (`10 Primary Features`)

| Feature | Type | Unit / Allowed Domain | Prediction-Time Availability |
|---|---|---|---|
| `area` | `float64` | Square meters (`m²`, required `12–1,500`) | User-provided required input |
| `rooms` | `Int64` | Room count (`1–15`, nullable) | User-provided input |
| `district` | `string` | 12 official Tashkent administrative districts | User-provided required input |
| `floor` | `Int64` | Unit floor (`1–55`, nullable for houses) | User-provided input |
| `total_floors` | `Int64` | Building total floors (`1–55`, `>= floor`, nullable) | User-provided input |
| `building_type` | `string` | `New building`, `Secondary`, `Unknown` | User-provided input |
| `property_type` | `string` | `Apartment`, `House`, `Townhouse` | User-provided input |
| `condition` | `string` | `Euro / Modern`, `Cosmetic / Good`, `Shell / Rough finish`, `Needs renovation`, `Unknown` | User-provided optional input |
| `latitude` | `float64` | WGS84 `41.15–41.45` (optional at inference; fallback to training district centroid) | Optional user input |
| `longitude` | `float64` | WGS84 `69.10–69.48` (optional at inference; fallback to training district centroid) | Optional user input |

## 3. Formal Data Leakage Audit (`PASSED = True`)
- **Excluded Identifiers & Metadata**: `listing_id`, `listing_url`, `title`, `description`, `collected_at`, `source_hash` are stripped from `modeling_dataset.parquet`.
- **Excluded Target-Derived Variables**: `price`, `currency`, `price_uzs`, and `price_per_sqm` (`price_usd / area`) are strictly prohibited from `MODEL_FEATURES`.
- **Split-Only Partition Metadata**: `property_group_id`, `published_at`, and `source` are retained in Parquet solely for Phase 6 group-aware and temporal splitting and are never passed into `X`.
