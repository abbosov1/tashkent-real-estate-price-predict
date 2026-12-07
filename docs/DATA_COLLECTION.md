# Data Collection & Provenance Methodology

## 1. Legal & Ethical Gatekeeping
Every candidate Uzbek property listing source was audited for `robots.txt`, HTTP security checkpoints, and verbatim Terms of Service (`docs/DATA_SOURCE_RESEARCH.md`) before writing a single line of collection code:
- **Excluded Sources**: `OLX.uz` (CloudFront HTTP 403), `Uybor.uz` (Rules Clause 1.4.1 anti-scraping prohibition), `Joymee.uz` (User Agreement Clause 14.1.з operator consent requirement), `Ayvon.uz` (Terms Section 5 anti-parsing/bot prohibition), `Urbo.uz` (`robots.txt` AI training ban), `Uysot.uz` (HTTP 429 gate), `Domtut.uz`, and `Immo.uz`.
- **Approved Sources**:
  1. **[Realt24.uz](https://realt24.uz/)**: `robots.txt` explicitly declares `Allow: /listing` and `Allow: /*?page=*$`, and site copyright explicitly authorizes reproduction and use with link attribution.
  2. **[Tashkent Etagi](https://tashkent.etagi.com/)**: `robots.txt` permits public SSR catalog pages (`/realty/?page=N`), and `/juridical-information/` + copyright permit material usage with mandatory hyperlink attribution.
  3. **[Central Bank of Uzbekistan](https://cbu.uz/ru/arkhiv-kursov-valyut/json/USD/)**: Official public JSON feed for USD/UZS reference rates (`1 USD = 12,084.47 UZS`, `05.12.2026`).

## 2. Pipeline Architecture (`src/data_collection/`)
- `base_collector.py`: Enforces `>= 1.0–1.15s` inter-request delays, exponential backoff via `urllib3.Retry`, immediate abort on `HTTP 401/403/429`, and resumable JSON checkpoints (`*_checkpoint.json`).
- `parser.py` & `normalizer.py`: Scrub seller phone numbers, user objects, and free-text phone digits **in memory before disk persistence**, map Russian/Uzbek/historical district names to the 12 official Tashkent districts, and compute deterministic `SHA-256` `source_hash` fingerprints.
- `validators.py` & `deduplicator.py`: Enforce schema completeness without converting missing values into zeros.

## 3. Collection & Cleaning Funnel (`v1.1.0`)
1. **Raw Retrieved**: `3,742` listings (`624` Realt24.uz + `3,118` Tashkent Etagi).
2. **Schema-Validated Tashkent Listings (`Phase 2`)**: `3,447` records (`295` non-Tashkent or invalid-floor/area records logged in `collection_rejected_listings.parquet`).
3. **Audited & Deduplicated Analytical Dataset (`Phase 3`)**: `3,133` records across `2,632` unique `property_group_id` clusters (`305` spatial/field duplicates and `9` price/rate/area data errors logged in `cleaning_rejected_listings.parquet`).
