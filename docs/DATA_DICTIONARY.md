# Data Dictionary — Tashkent Real Estate Price Prediction

## 1. Cleaned Listing Schema (`data/interim/cleaned_listings.parquet`)

| Column | Dtype | Nullable | Unit / Domain | Description | Used in Modeling `X`? |
|---|---|---|---|---|---|
| `listing_id` | `string` | No | Alphanumeric | Original portal listing identifier | **No** (ID) |
| `source` | `string` | No | `etagi`, `realt24` | Legally approved public source portal | **No** (Split/audit metadata only) |
| `listing_url` | `string` | No | HTTPS URL | Hyperlink attribution to public listing | **No** (Attribution/provenance) |
| `title` | `string` | No | Text | Listing headline | **No** (Free text) |
| `price` | `float64` | No | USD or UZS | Original listed amount | **No** (Raw target) |
| `currency` | `string` | No | `USD`, `UZS` | Original listed currency | **No** (Target metadata) |
| `price_usd` | `float64` | No | USD (`$`) | Normalized property price in USD | **TARGET (`y`)** |
| `price_uzs` | `float64` | No | UZS (`so'm`) | Normalized property price in UZS (`12,084.47 UZS/USD`) | **No** (Target equivalent) |
| `area` | `float64` | No | `m²` (`12–1,500`) | Total residential floor area in square meters | **Yes** |
| `rooms` | `Int64` | Yes | `1–15` | Number of residential rooms | **Yes** |
| `district` | `string` | No | 12 Tashkent districts | Canonical Tashkent administrative district (`tuman`) | **Yes** |
| `floor` | `Int64` | Yes | `1–55` | Property floor number (1-indexed above ground) | **Yes** |
| `total_floors` | `Int64` | Yes | `1–55` (`>= floor`) | Total building floors | **Yes** |
| `building_type` | `string` | No | `New building`, `Secondary`, `Unknown` | Primary (`новостройка`) vs secondary (`вторичка`) market | **Yes** |
| `property_type` | `string` | No | `Apartment`, `House`, `Townhouse` | Residential property structure category | **Yes** |
| `condition` | `string` | No | 5 standardized tiers | Renovation state (`Euro / Modern`, `Cosmetic / Good`, `Shell / Rough finish`, `Needs renovation`, `Unknown`) | **Yes** |
| `latitude` | `float64` | No* | WGS84 `41.15–41.45` | Property latitude (optional at inference time) | **Yes** |
| `longitude` | `float64` | No* | WGS84 `69.10–69.48` | Property longitude (optional at inference time) | **Yes** |
| `published_at` | `string` | Yes | ISO-8601 UTC | Listing publication timestamp (available on `realt24`) | **No** (Temporal split audit only) |
| `collected_at` | `string` | No | ISO-8601 UTC | Pipeline retrieval timestamp | **No** (Provenance) |
| `description` | `string` | Yes | PII-redacted text | Sanitized listing description | **No** |
| `source_hash` | `string` | No | SHA-256 hex | Deterministic record fingerprint | **No** |
| `property_group_id` | `string` | No | `grp_<12hex>` | Connected-component cluster ID for relisted/near-duplicate isolation | **No** (Group split key only) |

*\*Note: While `100%` of our cleaned dataset carries verified coordinates, `latitude` and `longitude` are treated as **optional** at online prediction time (falling back to training-set district centroids when omitted by a web user).*
