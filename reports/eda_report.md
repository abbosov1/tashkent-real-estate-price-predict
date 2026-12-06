# Exploratory Data Analysis Report — Tashkent Residential Real Estate

## 1. Dataset Overview
- **Cleaned Listing Count**: `1,995` validated residential sale listings in Tashkent city.
- **Unique Property Clusters (`property_group_id`)**: `1,765` (`230` near-duplicate/relisted records grouped to prevent split leakage).
- **Sources**: `2` legally permitted platforms (`Tashkent Etagi`: 1,464 listings; `Realt24.uz`: 531 listings).
- **Administrative Districts Covered**: All `12` official districts of Tashkent.
- **Coordinate Completeness**: `100.0%` of cleaned records carry verified WGS84 latitude/longitude inside Tashkent bounds.

---

## 2. Price Analysis
- **Median Property Price**: **`$89,870.00`** USD.
- **Average (Mean) Property Price**: **`$110,276.18`** USD (standard deviation `$105,775.24` USD).
- **Why Mean > Median**: As shown in `01_price_histogram.png` and `02_price_boxplot.png`, residential property prices exhibit classic right-skewness driven by large multi-room central apartments and detached houses/cottages reaching up to `$2,200,000`. A log-scale transformation (`log1p(price_usd)`) produces a near-symmetric bell curve, suggesting log-target or tree-based nonlinear modeling will handle upper-tail variance substantially better than unregularized linear models.
- **Price per Square Meter (`$/m²`)**: Median **`$1,471.70/m²`**, mean **`$1,561.44/m²`** (`03_price_per_sqm_distribution.png`).

### District Price Comparison (Ordered by Median `$/m²`)

| District | Listings | Median Price (USD) | Mean Price (USD) | Median Price / m² (USD) | Median Area (m²) |
|---|---:|---:|---:|---:|---:|
| Yakkasaroy | 123 | $135,000 | $159,598 | $1,812 | 71.3 |
| Mirabad | 287 | $115,000 | $134,286 | $1,667 | 67.2 |
| Shayxontohur | 49 | $115,000 | $162,203 | $1,564 | 70.0 |
| Mirzo Ulugbek | 449 | $91,000 | $119,167 | $1,514 | 60.0 |
| Yunusobod | 160 | $105,000 | $128,772 | $1,443 | 72.0 |
| Yashnobod | 556 | $77,500 | $89,165 | $1,379 | 58.0 |
| Chilonzor | 79 | $72,500 | $84,435 | $1,375 | 54.3 |
| Uchtepa | 37 | $69,000 | $84,465 | $1,308 | 54.0 |
| Bektemir | 137 | $80,231 | $76,020 | $1,296 | 67.8 |
| Olmazor | 36 | $93,500 | $107,304 | $1,269 | 72.0 |
| Sergeli | 55 | $67,500 | $75,264 | $1,069 | 60.0 |
| Yangihayot | 27 | $67,900 | $73,481 | $1,036 | 66.0 |

- **Highest-Priced Districts**: Central business and diplomatic districts lead the market — **`Yakkasaroy`** commands the highest median price per square meter, while **`Yakkasaroy`** has the highest median total listing price (`04_district_price_comparison.png`).
- **Most Affordable Districts**: Peripheral southern/eastern districts — **`Yangihayot`** and **`Sergeli`** — exhibit the lowest median `$/m²` and total prices, reflecting greater distance from the central metro core and high-supply peripheral developments.

---

## 3. Area and Room Count Analysis
- **Median Area**: `64.0 m²` (mean `72.1 m²`).
- **Area vs Total Price**: Total floor area is the single strongest continuous predictor of total price, with a Spearman rank correlation of **`0.7759`** (`05_area_vs_price_scatter.png` and `08_correlation_heatmap.png`). Variance widens heteroscedastically as area increases (`fan shape`), reinforcing the importance of quantile/conformal prediction intervals in Phase 12.
- **Rooms vs Area and Price**: Room count correlates strongly with both area and price (Spearman `r = 0.6918` with `price_usd`, `06_rooms_vs_price.png`), stepping up systematically from 1-room units to 4+ room family apartments and houses.

---

## 4. Building Characteristics & Condition Analysis

### Apartments: New Buildings vs Secondary Market

| Building Type | Listings | Median Price (USD) | Median Price / m² (USD) | Median Area (m²) |
|---|---:|---:|---:|---:|
| New building | 1471 | $87,459 | $1,467 | 61.0 |
| Secondary | 458 | $100,000 | $1,513 | 67.0 |

### Renovation Condition Comparison

| Condition | Listings | Median Price (USD) | Median Price / m² (USD) |
|---|---:|---:|---:|
| Euro / Modern | 651 | $99,000 | $1,623 |
| Shell / Rough finish | 527 | $91,430 | $1,511 |
| Unknown | 238 | $90,000 | $1,382 |
| Cosmetic / Good | 490 | $76,973 | $1,374 |
| Needs renovation | 89 | $79,000 | $1,277 |

- **New Building vs Secondary Market (`07_building_type_comparison.png`)**: New-build apartments tend to have larger median floorplates (`area`), whereas secondary-market apartments are more frequently sold move-in ready (`Euro / Modern` or `Cosmetic / Good`), whereas a substantial share of new buildings are listed in `Shell / Rough finish` (`коробка` / `черновая отделка`), which discounts `$/m²` relative to turnkey designer renovations! Interaction between `building_type` and `condition` is therefore critical for tree models.
- **Floor & Building Height**: In `08_correlation_heatmap.png`, `total_floors` correlates positively with newer high-rise developments; extreme top floors in older walk-up secondary buildings (`floor == total_floors` when `total_floors <= 5`) often trade at a slight discount compared to middle floors.

---

## 5. Geographic Analysis (`10_geographic_price_map.png`)
- Plotting all `1,995` properties by exact `(longitude, latitude)` reveals a pronounced **concentric radial gradient** centered around Amir Temur Square / Mirabad / Yakkasaroy / central Mirzo Ulugbek (`~41.311°N, 69.279°E`), where `$/m²` exceeds `$1,700–$2,500+/m²`, tapering smoothly outward toward Sergeli, Yangihayot, and Bektemir (`~$900–$1,250/m²`).
- Consequently, engineered distance-to-city-center and spatial cluster/coordinate features (fit strictly on training data) should provide strong continuous location signal alongside categorical `district`.

---

## 6. Potential Data Leakage & Sampling Bias Warnings
1. **Strict Target Leakage Prohibition**: `eda_price_per_sqm` (`price_usd / area`) was computed **exclusively in memory** for descriptive charts in this EDA. It is **completely excluded** from the Phase 5 modeling dataset.
2. **Source & Inventory Sampling Bias**:
   - Online active-listing portals represent **asking prices**, not notarized closing transaction prices (negotiation discounts in Tashkent typically range 3–8%).
   - Listing volume is heavily concentrated in high-development eastern/central corridors (`Yashnobod`: 556, `Mirzo Ulugbek`: 449, `Mirabad`: 287), whereas `Yangihayot` (27), `Olmazor` (36), and `Uchtepa` (37) have smaller sample counts. Subgroup error and interval coverage must be audited explicitly on smaller districts in Phases 10 and 12.
   - `source` (`etagi` vs `realt24`) correlates with missingness in `condition` (`09_missing_values_chart.png`) and is excluded from inference features because an end user entering a property into our predictor does not have a portal `source`.
