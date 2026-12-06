# Data Source Research and Legal Collection Strategy

**Audit Date**: 2026-12-06  
**Project**: Tashkent Real Estate Price Prediction  
**Methodology**: Direct empirical inspection of `robots.txt`, HTTP security headers, public sitemaps, and verbatim Terms of Service / User Agreements (`Пользовательское соглашение`, `Правила пользования`, `Ommaviy offerta`, and copyright reproduction notices) prior to any data collection.

---

## 1. Executive Summary Table

| # | Source Name | URL | Data Availability | Collection Method | Permission Status | Decision |
|---|---|---|---|---|---|---|
| 1 | **OLX Uzbekistan** | `https://www.olx.uz/` | High | N/A (Blocked by WAF) | CloudFront `HTTP 403` blocks automated requests even on `/robots.txt` | **REJECTED** |
| 2 | **Uybor** | `https://uybor.uz/` | High | N/A (Prohibited by ToS) | `robots.txt` allows `*`, but `/page/rules-uybor` Clauses 1.4.1 & 3.2 explicitly ban scraping/parsing | **REJECTED** |
| 3 | **Joymee** | `https://joymee.uz/` | High (~45k+ URLs) | N/A (Requires consent) | `robots.txt` allows `/`, but User Agreement (`/api/convert?lang=ru`, Clause 14.1.з) bans automated scripts/parsers without Operator consent | **NEEDS_AUTHORIZATION** |
| 4 | **Urbo.uz** | `https://urbo.uz/` | Medium | N/A (Prohibited) | `robots.txt` explicitly prohibits automated collection and AI/ML model training | **REJECTED** |
| 5 | **Uysot.uz** | `https://uysot.uz/` | Medium | N/A (Anti-bot gate) | Vercel Security Checkpoint returns `HTTP 429` challenge on `/robots.txt` | **REJECTED** |
| 6 | **Domtut.uz** | `https://domtut.uz/` | Medium | N/A (Restricted ToS) | `/rules` restricts copying/use of site content strictly to personal viewing without written consent | **REJECTED** |
| 7 | **Immo.uz** | `https://immo.uz/` | Low–Medium | N/A (Restricted ToS) | `/polzovatelskoe-soglashenie` prohibits copying or using site content without prior written permission | **REJECTED** |
| 8 | **Realt24.uz** | `https://realt24.uz/` | ~624 active Tashkent residential sale listings | Rate-limited SSR HTML (`__NEXT_DATA__`) on `Allow` routes | `robots.txt` explicitly `Allow: /listing` & `Allow: /*?page=*$`; official reproduction notice explicitly permits copying and other use with link attribution | **APPROVED** |
| 9 | **Tashkent Etagi** | `https://tashkent.etagi.com/` | ~3,545 flats + ~118 houses in Tashkent | Rate-limited SSR HTML (`var data`) on public `/realty/` & `/realty_out/` pages | `robots.txt` permits public catalog routes; official copyright & `/juridical-information/` permit material use with mandatory hyperlink attribution | **APPROVED** |
| 10 | **Central Bank of Uzbekistan (CBU)** | `https://cbu.uz/ru/arkhiv-kursov-valyut/json/USD/` | Official USD/UZS rate | Official public JSON endpoint | Public government statistical/monetary API | **APPROVED** *(FX Reference)* |
| 11 | **Ayvon** | `https://ayvon.uz/` | High (MLS Tashkent) | N/A (Prohibited by ToS) | `robots.txt` allows `/`, but `/ru/terms/` Section 5 (*Правила сообщества: нулевая терпимость*) explicitly bans parsing, mass copying of listings, bots, and bypassing restrictions | **REJECTED** |

---

## 2. Source-by-Source Detailed Assessment

### 2.1 Joymee (`https://joymee.uz/`)
- **Name**: Joymee (operated by OOO «KABIRJANOV IT GROUP»)
- **URL**: `https://joymee.uz/`
- **Data availability**: High (`sitemap-listings-1.xml` and `sitemap-listings-2.xml` index >45,000 listings across Uzbekistan).
- **Collection method**: Public SSR pages and `/api/v1` JSON backend.
- **Permission status**:
  - `robots.txt` sets `User-agent: *`, `Allow: /`, disallowing `/auth/`, `/profile/`, `/favorites`, `/announcements/entity`, `/seller/search`, `/*?*tab=map`, `/components`.
  - However, inspection of the platform's SPA User Agreement (`https://joymee.uz/api/convert?lang=ru`, Edition dated January 1, 2026) revealed **Clause 14.1(з)**: *"Пользователю запрещается: ... з) использовать автоматизированные скрипты, ботов, парсеры, роботов или иные средства без согласия Оператора"*.
- **Restrictions**: Automated scripts and parsers require prior operator authorization; free-text descriptions occasionally contain seller phone numbers.
- **Limitations**: Cannot be scraped autonomously without written consent from OOO «KABIRJANOV IT GROUP».
- **Decision**: **`NEEDS_AUTHORIZATION`** (Not used in automated pipeline).

---

### 2.2 OLX Uzbekistan (`https://www.olx.uz/`)
- **Name**: OLX Uzbekistan
- **URL**: `https://www.olx.uz/`
- **Data availability**: High on web UI, blocked to automated HTTP clients.
- **Collection method**: None permitted without official partner API credentials.
- **Permission status**: Direct GET request to `https://www.olx.uz/robots.txt` returned CloudFront `403 ERROR: The request could not be satisfied. Request blocked.`
- **Restrictions**: Active WAF/anti-bot blocking. Per project engineering rules, anti-bot mechanisms and access restrictions must never be bypassed.
- **Limitations**: Completely inaccessible to respectful automated HTTP clients.
- **Decision**: **`REJECTED`**.

---

### 2.3 Uybor (`https://uybor.uz/` / `https://www.uybor.uz/`)
- **Name**: Uybor (operated by OOO «Seide International»)
- **URL**: `https://uybor.uz/`
- **Data availability**: High for Tashkent apartments and houses.
- **Collection method**: None permitted without operator agreement.
- **Permission status**:
  - `robots.txt` contains `User-agent: *` with `Disallow: /admin/`, `/cgi-bin/`, `/tmp/`.
  - However, `/page/rules-uybor` **Clause 1.4.1** explicitly states: *"Пользователь не может быть (автоматизированной) информационной системой, выполняющей определенные задачи по просмотру, копированию, распространению, любой информации на Портале... (например, scraping, parsing и т.д.)"*, and **Clause 3.2** prohibits copying, compiling, or reproducing portal materials without consent.
- **Restrictions**: Explicit contractual ban on scraping and parsing.
- **Limitations**: Cannot be legally scraped despite permissive `robots.txt`.
- **Decision**: **`REJECTED`**.

---

### 2.4 Urbo.uz, Uysot.uz, Domtut.uz, and Immo.uz
- **Urbo.uz (`https://urbo.uz/`)**: `robots.txt` header comment explicitly forbids automated parsing and AI/ML model training (`"Автоматизированный сбор данных (парсинг), обучение моделей ИИ и извлечение базы объявлений запрещены"`). **Decision**: **`REJECTED`**.
- **Uysot.uz (`https://uysot.uz/`)**: Protected by Vercel Security Checkpoint (`HTTP 429` JS challenge on `/robots.txt`). **Decision**: **`REJECTED`**.
- **Domtut.uz (`https://domtut.uz/`)**: `/rules` restricts copying and usage of portal content without written consent of the Administration. **Decision**: **`REJECTED`**.
- **Immo.uz (`https://immo.uz/`)**: `/polzovatelskoe-soglashenie` prohibits copying or distributing site content without prior written authorization. **Decision**: **`REJECTED`**.
- **Ayvon (`https://ayvon.uz/`)**: Although `robots.txt` sets `Allow: /` (disallowing `/api/`), `/ru/terms/` Section 5 (*Правила сообщества: нулевая терпимость*) explicitly states: *"Запрещается ... парсинг, массовое копирование объявлений или контактов, использование ботов, обход ограничений или вмешательство в работу сервиса"*. Bypassing anti-bot controls or violating explicit Terms of Service is strictly prohibited. **Decision**: **`REJECTED`**.

---

### 2.5 Realt24.uz (`https://realt24.uz/`) — PRIMARY APPROVED SOURCE 1
- **Name**: Realt24.uz (operated by OOO «PROPTECH GLOBAL»)
- **URL**: `https://realt24.uz/`
- **Data availability**: ~624 active residential sale listings in Tashkent city (`553` apartments across secondary & new builds, `66` houses/cottages, `5` townhouses), containing `id`, `price` (`usd` & `uzs`), `currency`, `rooms`, `area`, `floor`, `total_floors`, `subCategory` (building/property type), `address.fullAddress` (Tashkent district), `address.geoLocation` (`latitude`, `longitude`), `publishedAt` ISO-8601 timestamp, and `description`.
- **Collection method**: Polite, rate-limited (`>= 1.0s` interval) HTTP GET requests to SSR catalog routes explicitly allowed by `robots.txt` (`/ru/tashkent/kupit/kvartiry/?page=N`, `/ru/tashkent/kupit/doma-i-kottedzhi/?page=N`, `/ru/tashkent/kupit/taunhausy/?page=N`), parsing Next.js `__NEXT_DATA__` SSR state.
- **Permission status**:
  - `robots.txt` explicitly declares for `User-agent: *`: `Allow: /listing` and `Allow: /*?page=*$`, and publishes `listings-sitemap.xml` and `seo-pages-sitemap.xml`.
  - Official reproduction policy (`footer.reproduction`) explicitly states: *"© Realt24 — Воспроизводство, копирование, тиражирование, распространение и иное использование информации с сайта «REALT24.UZ» возможно с указанием ссылки на сайт"*.
- **Restrictions & Compliance Controls**:
  1. **Mandatory Attribution**: Every collected record retains its exact `listing_url` (`https://realt24.uz/ru/listing/{id}/`) and `source="realt24"`, and source attribution is displayed in project documentation and UI.
  2. **Strict `robots.txt` Compliance**: Never request `/login`, `/signup`, `/search`, `/profile`, `/ads`, `/chats`, or multi-query URLs disallowed by `Disallow: /*?*` (only `?page=N` matching `Allow: /*?page=*$` and `/listing/` are used).
  3. **Zero PII Collection**: Raw payloads contain `phone` and `propertyUser`; our collector strips `phone`, `propertyUser`, `imageSets`, and regex-redacts phone numbers inside `description` **in memory prior to saving raw snapshots**.
- **Limitations**: Smaller total active inventory (~624 Tashkent sale listings) and renovation `condition` is not always explicitly structured as a standalone field unless mentioned in title/description.
- **Decision**: **`APPROVED`**.

---

### 2.6 Tashkent Etagi (`https://tashkent.etagi.com/`) — PRIMARY APPROVED SOURCE 2
- **Name**: Tashkent Etagi (`tashkent.etagi.com`)
- **URL**: `https://tashkent.etagi.com/`
- **Data availability**: ~3,545 apartments (`/realty/`) and ~118 houses (`/realty_out/`) for sale in Tashkent city (`city_id=1706`), with structured `object_id`, `price` (USD / `у.е.`), `square` (area in m²), `rooms`, `floor`, `floors` (total building floors), `keep` (mapped via `flatsKeepList` to explicit renovation condition), `newhouses_id` (new building vs secondary market), `la` / `lo` (latitude & longitude), and `meta.city_district` (Tashkent administrative district).
- **Collection method**: Polite, rate-limited (`>= 1.2s` interval) HTTP GET requests strictly to public SSR catalog pages (`https://tashkent.etagi.com/realty/?page=N` and `https://tashkent.etagi.com/realty_out/?page=N`), reading the embedded SSR `var data = {...}` state without calling any internal API.
- **Permission status**:
  - `robots.txt` sets `User-agent: *`, allows `/realty/` and `/realty_out/` with `?page=N` pagination (`Clean-param: ...&page&...`), and publishes `Sitemap: https://tashkent.etagi.com/sitemap/sitemap.xml`.
  - Official legal page (`/juridical-information/`) and site-wide copyright notice state: *"© 2020-2026 Компания «Этажи». Все права защищены. При использовании материалов гиперссылка обязательна."* No anti-scraping or AI-prohibition clause exists in `/juridical-information/`.
- **Restrictions & Compliance Controls**:
  1. **Mandatory Hyperlink Attribution**: Every record preserves `listing_url` (`https://tashkent.etagi.com/realty/{object_id}/` or `/realty_out/{object_id}/`) and `source="etagi"`, with explicit hyperlink attribution in documentation and UI.
  2. **Strict `robots.txt` Compliance**: Never access disallowed paths (`*/page-*/page-`, `/realtors/*/*/`, `/backend/`, `/msearcher_ajax.php`, `/rest/`, `/getpage`, `/userdata`, `/auth`).
  3. **Zero PII Collection**: Strip `user_id`, realtor identifiers, and media URLs in memory before writing raw records to disk.
- **Limitations**: SSR catalog payload (`lists.flats`) does not include an explicit `published_at` timestamp (recorded as `null` rather than fabricated, while `Realt24.uz` records carry exact `publishedAt` timestamps).
- **Decision**: **`APPROVED`**.

---

### 2.7 Central Bank of the Republic of Uzbekistan (`https://cbu.uz/`) — FX REFERENCE
- **Name**: Central Bank of the Republic of Uzbekistan Official Exchange Rate API
- **URL**: `https://cbu.uz/ru/arkhiv-kursov-valyut/json/USD/`
- **Data availability**: Official daily UZS per 1 USD exchange rate with official publication date (`Rate: "12084.47"`, `Date: "05.12.2026"`).
- **Permission status**: Public open government API.
- **Decision**: **`APPROVED`** (Used in Phases 2 & 3 for traceable, auditable USD/UZS normalization).

---

## 3. Combined Collection & Privacy Governance Plan

1. **Target Sample Size**: Collect ~600 residential sale listings from **Realt24.uz** and ~1,800 residential sale listings from **Tashkent Etagi** -> **~2,400 genuine Tashkent residential listings** (well within the 1,000–3,000 target after deduplication and cleaning).
2. **Respectful Rate Limiting & Retries**: Enforce `>= 1.0–1.2s` minimum inter-request delay, custom transparent `User-Agent`, exponential backoff for transient DNS/HTTP 5xx errors, and immediate halt on any `HTTP 403` / `429` status.
3. **In-Memory PII Sanitization**: Drop all seller/agent contact fields (`phone`, `propertyUser`, `user_id`, `contacts`) and redact phone-number digit sequences from free-text descriptions prior to persisting raw snapshots.
4. **Cross-Source Deduplication**: Because the same Tashkent apartment may be listed on both Realt24.uz and Tashkent Etagi, Phase 3 and Phase 6 will perform coordinate + district + rooms + floor + area + price cluster matching so cross-platform duplicates never leak across train/validation/test splits.
