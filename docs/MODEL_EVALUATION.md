# Final Model Evaluation and Error Analysis (Phase 10)

## 1. Locked Test Set Results (`n = 472` Unseen Properties)

| Model | Test MAE (USD) | Test RMSE (USD) | Test $R^2$ | Test MedAE (USD) | Test MAPE | Within ±15% | Within ±20% |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`CatBoost Regressor (Tuned Champion)`** | **$20,329.03** | **$77,822.01** | **0.6329** | **$6,097.26** | **12.18%** | **76.7%** | **84.1%** |
| Linear Regression | $26,588.36 | $60,494.23 | 0.7782 | $11,776.17 | 21.00% | 54.5% | 66.3% |
| Log-Target Ridge Regression | $28,883.69 | $108,653.48 | 0.2844 | $10,751.62 | 19.06% | 57.2% | 67.8% |
| Median Dummy Regressor | $49,374.21 | $130,769.89 | -0.0365 | $25,704.50 | 38.72% | 23.9% | 32.6% |
| Mean Dummy Regressor | $54,334.76 | $128,456.30 | -0.0002 | $37,500.00 | 53.91% | 19.9% | 27.8% |

- **Median Percentage Error (`MdAPE`)**: **`7.28%`** (Within ±10%: `63.4%`).
- **Improvement over Strongest Linear Baseline**: **`23.54%` reduction in Test MAE**.
- **Underprediction vs Overprediction Split**: `47.5%` underpredicted vs `52.5%` overpredicted (well-balanced around zero median residual).

---

## 2. Segment-Level Performance Breakdown

### 2.1 By Tashkent District

| District | Test Count | MAE (USD) | MedAE (USD) | MAPE (%) | Within ±15% | Mean Signed Bias |
|---|---:|---:|---:|---:|---:|---:|
| Yashnobod | 144 | $9,482 | $5,472 | 9.17% | 81.9% | $-1,330 |
| Mirzo Ulugbek | 125 | $28,808 | $7,038 | 13.06% | 76.8% | $-5,617 |
| Mirabad | 51 | $35,752 | $5,103 | 15.42% | 72.5% | $-7,580 |
| Bektemir | 48 | $4,859 | $3,996 | 7.66% | 93.8% | $+155 |
| Yunusobod | 27 | $26,223 | $14,716 | 19.16% | 59.3% | $+4,491 |
| Yakkasaroy | 21 | $31,510 | $17,189 | 17.68% | 47.6% | $-8,011 |
| Olmazor | 18 | $4,020 | $2,400 | 4.97% | 88.9% | $-841 |
| Chilonzor | 13 | $13,022 | $8,786 | 12.76% | 76.9% | $+3,280 |
| Sergeli | 8 | $8,858 | $3,686 | 10.48% | 75.0% | $-2,525 |
| Shayxontohur | 7 | $101,970 | $50,615 | 33.90% | 14.3% | $-80,783 |
| Uchtepa | 5 | $29,723 | $7,081 | 27.50% | 60.0% | $+9,540 |
| Yangihayot | 5 | $5,552 | $3,988 | 7.81% | 80.0% | $+4,819 |

### 2.2 By Price Segment

| Price Segment | Test Count | MAE (USD) | MedAE (USD) | MAPE (%) | Within ±15% | Mean Signed Bias |
|---|---:|---:|---:|---:|---:|---:|
| Economy (<$65k) | 109 | $6,069 | $4,207 | 11.34% | 76.2% | $+3,681 |
| Mid-Market ($65k-$110k) | 206 | $6,445 | $4,770 | 7.69% | 88.3% | $+1,693 |
| Upper-Mid ($110k-$200k) | 121 | $23,308 | $13,446 | 16.05% | 66.9% | $+4,844 |
| Luxury (>$200k) | 36 | $132,943 | $52,741 | 27.41% | 44.4% | $-87,285 |

### 2.3 By Property Area Band

| Area Segment | Test Count | MAE (USD) | MedAE (USD) | MAPE (%) | Within ±15% |
|---|---:|---:|---:|---:|---:|
| Compact (<50 m²) | 170 | $5,647 | $4,025 | 8.82% | 84.1% |
| Standard (50-80 m²) | 197 | $10,871 | $6,092 | 9.59% | 80.2% |
| Large (80-120 m²) | 68 | $19,962 | $12,216 | 13.92% | 72.1% |
| XL / House (>120 m²) | 37 | $138,822 | $64,010 | 38.22% | 32.4% |

### 2.4 By Building Type

| Building Type | Test Count | MAE (USD) | MedAE (USD) | MAPE (%) | Within ±15% |
|---|---:|---:|---:|---:|---:|
| New building | 374 | $8,461 | $4,878 | 8.75% | 84.8% |
| Secondary | 79 | $36,388 | $13,893 | 20.69% | 48.1% |
| Unknown | 19 | $187,177 | $65,495 | 44.33% | 36.8% |

---

## 3. Temporal & Geographic Stress Tests
- **Chronological Temporal Holdout (`Realt24` Timestamped Subset, `n = 81`)**: MAE `$78,886`, MAPE `26.74%`, $R^2 = 0.3271$ (higher MAE than apartment-heavy split because `Realt24` contains all detached houses/cottages up to `$2.2M`).
- **Leave-One-District-Out Spatial Generalization** (evaluating pure coordinate + structural interpolation when an entire administrative district is removed from training):

| Held-Out District | Test Rows | LODO MAE (USD) | LODO MAPE (%) | Within ±20% |
|---|---:|---:|---:|---:|
| Bektemir | 273 | $10,545 | 12.65% | 84.2% |
| Mirabad | 286 | $27,075 | 17.35% | 78.3% |
| Mirzo Ulugbek | 705 | $43,624 | 22.39% | 50.2% |
| Olmazor | 102 | $17,678 | 17.81% | 71.6% |
| Yakkasaroy | 109 | $64,527 | 21.13% | 55.0% |
| Yashnobod | 816 | $13,240 | 14.15% | 82.3% |
| Yunusobod | 151 | $37,714 | 20.79% | 61.6% |

---

## 4. Deep-Dive on Worst 10 Individual Test Errors

| District | Property (Building) | Condition | Area (m²) | Actual USD | Predicted USD | Abs Error USD | Rel Error % |
|---|---|---|---:|---:|---:|---:|---:|
| Mirzo Ulugbek | House (Unknown) | Euro / Modern | 1200.0 | $2,200,000 | $860,961 | $1,339,039 | 60.9% |
| Mirabad | House (Unknown) | Euro / Modern | 520.0 | $1,050,000 | $570,394 | $479,606 | 45.7% |
| Mirzo Ulugbek | House (Unknown) | Euro / Modern | 350.0 | $270,000 | $664,147 | $394,147 | 146.0% |
| Mirzo Ulugbek | House (Unknown) | Euro / Modern | 368.0 | $360,000 | $685,185 | $325,185 | 90.3% |
| Mirabad | Apartment (Secondary) | Euro / Modern | 137.0 | $550,000 | $245,597 | $304,403 | 55.4% |
| Shayxontohur | Apartment (Secondary) | Euro / Modern | 126.0 | $570,000 | $312,783 | $257,217 | 45.1% |
| Shayxontohur | Apartment (Secondary) | Euro / Modern | 55.0 | $330,000 | $111,199 | $218,801 | 66.3% |
| Yashnobod | Apartment (Secondary) | Unknown | 104.0 | $360,000 | $152,443 | $207,557 | 57.6% |
| Mirzo Ulugbek | House (Unknown) | Unknown | 174.0 | $200,000 | $395,348 | $195,348 | 97.7% |
| Mirabad | Apartment (Secondary) | Unknown | 170.0 | $185,000 | $352,508 | $167,508 | 90.5% |

### Root-Cause Findings from Worst Errors
1. **Unobserved Land Plot Size (`сотки`) on Detached Houses**: In Tashkent, a `200 m²` house on `2 сотки` in Sergeli vs `8 сотки` of prime land in Mirzo Ulugbek or Shayxontohur can differ by `$300,000+`. Because our unified schema models floor `area` (`m²`) without land-lot acreage (`сотки`), detached houses (`>150 m²`) dominate the largest dollar errors and exhibit regression-to-the-mean underprediction above `$300,000`.
2. **Bespoke Luxury Penthouses & Unlisted Prestige Complexes**: Ultra-luxury units with bespoke designer furnishings or prestige residential complex branding (`ЖК`) carry idiosyncratic asking premiums not fully captured by categorical `condition = "Euro / Modern"`.
3. **Sparse Peripheral Districts**: Districts with `< 40` total listings (`Yangihayot`, `Olmazor`, `Uchtepa`) have wider statistical sampling variance, which we surface transparently through our reliability indicator in Phase 12.

---

## 5. Model Acceptance Policy & Decision
- **Policy Criteria**:
  1. Meaningful outperformance (`>= 15%` MAE reduction) over the strongest linear baseline on locked test data.
  2. Median relative error (`MdAPE`) `<= 15%` and `>= 65%` of test properties within `±20%` for standard residential valuation guidance.
  3. Explicit uncertainty intervals and reliability warnings for sparse districts and houses/luxury properties (`>$200k`).
- **Decision**: **`ACCEPTED`** for **informational residential market estimation** (strictly not a certified legal/bank appraisal).
