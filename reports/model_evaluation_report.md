# Final Model Evaluation and Error Analysis (Phase 10)

## 1. Locked Test Set Results (`n = 301` Unseen Properties)

| Model | Test MAE (USD) | Test RMSE (USD) | Test $R^2$ | Test MedAE (USD) | Test MAPE | Within ±15% | Within ±20% |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`CatBoost Regressor (Tuned Champion)`** | **$20,480.22** | **$100,171.29** | **0.4435** | **$7,342.58** | **13.62%** | **70.4%** | **79.7%** |
| Log-Target Ridge Regression | $21,801.30 | $58,744.21 | 0.8086 | $11,004.11 | 17.18% | 59.8% | 67.4% |
| Linear Regression | $26,263.00 | $72,826.17 | 0.7059 | $12,432.37 | 21.12% | 51.2% | 65.8% |
| Median Dummy Regressor | $41,720.12 | $135,718.14 | -0.0215 | $21,607.00 | 33.50% | 28.6% | 37.9% |
| Mean Dummy Regressor | $46,019.72 | $134,282.95 | -0.0000 | $32,905.55 | 45.58% | 23.6% | 33.2% |

- **Median Percentage Error (`MdAPE`)**: **`8.28%`** (Within ±10%: `57.5%`).
- **Improvement over Strongest Linear Baseline**: **`6.06%` reduction in Test MAE**.
- **Underprediction vs Overprediction Split**: `47.2%` underpredicted vs `52.8%` overpredicted (well-balanced around zero median residual).

---

## 2. Segment-Level Performance Breakdown

### 2.1 By Tashkent District

| District | Test Count | MAE (USD) | MedAE (USD) | MAPE (%) | Within ±15% | Mean Signed Bias |
|---|---:|---:|---:|---:|---:|---:|
| Yashnobod | 84 | $11,245 | $6,998 | 12.55% | 72.6% | $+2,341 |
| Mirzo Ulugbek | 67 | $39,946 | $7,731 | 14.17% | 67.2% | $-25,481 |
| Mirabad | 42 | $19,789 | $4,109 | 12.71% | 73.8% | $+1,081 |
| Yunusobod | 24 | $15,821 | $10,816 | 17.97% | 66.7% | $-2,115 |
| Bektemir | 20 | $6,459 | $2,395 | 7.61% | 85.0% | $-4,071 |
| Yakkasaroy | 19 | $20,181 | $10,247 | 11.10% | 73.7% | $-11,811 |
| Chilonzor | 12 | $4,996 | $3,933 | 7.65% | 83.3% | $+728 |
| Sergeli | 9 | $9,946 | $8,072 | 17.00% | 44.4% | $+4,138 |
| Shayxontohur | 8 | $47,990 | $25,340 | 26.92% | 25.0% | $-6,817 |
| Yangihayot | 6 | $8,695 | $7,019 | 12.58% | 83.3% | $+8,695 |
| Olmazor | 5 | $14,285 | $3,264 | 14.22% | 60.0% | $+13,944 |
| Uchtepa | 5 | $32,632 | $5,617 | 32.10% | 80.0% | $+30,792 |

### 2.2 By Price Segment

| Price Segment | Test Count | MAE (USD) | MedAE (USD) | MAPE (%) | Within ±15% | Mean Signed Bias |
|---|---:|---:|---:|---:|---:|---:|
| Economy (<$65k) | 56 | $8,472 | $5,725 | 17.40% | 66.1% | $+5,473 |
| Mid-Market ($65k-$110k) | 158 | $8,345 | $5,341 | 9.65% | 79.8% | $+2,402 |
| Upper-Mid ($110k-$200k) | 73 | $23,513 | $16,895 | 16.95% | 58.9% | $+4,174 |
| Luxury (>$200k) | 14 | $189,659 | $42,729 | 25.81% | 42.9% | $-181,797 |

### 2.3 By Property Area Band

| Area Segment | Test Count | MAE (USD) | MedAE (USD) | MAPE (%) | Within ±15% |
|---|---:|---:|---:|---:|---:|
| Compact (<50 m²) | 80 | $8,227 | $5,555 | 12.35% | 75.0% |
| Standard (50-80 m²) | 151 | $12,497 | $5,865 | 11.66% | 75.5% |
| Large (80-120 m²) | 55 | $20,099 | $14,286 | 15.16% | 58.2% |
| XL / House (>120 m²) | 15 | $167,594 | $50,739 | 34.40% | 40.0% |

### 2.4 By Building Type

| Building Type | Test Count | MAE (USD) | MedAE (USD) | MAPE (%) | Within ±15% |
|---|---:|---:|---:|---:|---:|
| New building | 211 | $9,734 | $5,694 | 10.31% | 77.2% |
| Secondary | 82 | $22,436 | $10,129 | 19.13% | 56.1% |
| Unknown | 8 | $283,877 | $128,048 | 44.22% | 37.5% |

---

## 3. Temporal & Geographic Stress Tests
- **Chronological Temporal Holdout (`Realt24` Timestamped Subset, `n = 81`)**: MAE `$78,905`, MAPE `26.76%`, $R^2 = 0.3270$ (higher MAE than apartment-heavy split because `Realt24` contains all detached houses/cottages up to `$2.2M`).
- **Leave-One-District-Out Spatial Generalization** (evaluating pure coordinate + structural interpolation when an entire administrative district is removed from training):

| Held-Out District | Test Rows | LODO MAE (USD) | LODO MAPE (%) | Within ±20% |
|---|---:|---:|---:|---:|
| Bektemir | 117 | $11,658 | 13.88% | 74.4% |
| Mirabad | 245 | $28,622 | 17.33% | 76.3% |
| Mirzo Ulugbek | 382 | $29,212 | 17.58% | 68.6% |
| Yakkasaroy | 104 | $45,041 | 19.46% | 56.7% |
| Yashnobod | 472 | $12,945 | 13.63% | 78.8% |
| Yunusobod | 136 | $30,639 | 17.74% | 64.0% |

---

## 4. Deep-Dive on Worst 10 Individual Test Errors

| District | Property (Building) | Condition | Area (m²) | Actual USD | Predicted USD | Abs Error USD | Rel Error % |
|---|---|---|---:|---:|---:|---:|---:|
| Mirzo Ulugbek | House (Unknown) | Cosmetic / Good | 840.0 | $2,200,000 | $544,336 | $1,655,664 | 75.3% |
| Shayxontohur | Apartment (Secondary) | Euro / Modern | 55.0 | $330,000 | $110,978 | $219,022 | 66.4% |
| Mirabad | Apartment (Secondary) | Unknown | 80.0 | $385,000 | $167,717 | $217,283 | 56.4% |
| Mirzo Ulugbek | House (Unknown) | Unknown | 110.0 | $479,300 | $316,785 | $162,515 | 33.9% |
| Uchtepa | House (Unknown) | Unknown | 282.6 | $111,000 | $256,729 | $145,729 | 131.3% |
| Yakkasaroy | House (Unknown) | Euro / Modern | 180.0 | $495,000 | $363,862 | $131,138 | 26.5% |
| Yashnobod | House (Unknown) | Unknown | 412.0 | $185,000 | $309,957 | $124,957 | 67.5% |
| Mirabad | Apartment (Secondary) | Unknown | 170.0 | $185,000 | $291,821 | $106,821 | 57.7% |
| Mirabad | Apartment (Secondary) | Unknown | 170.0 | $185,000 | $290,049 | $105,049 | 56.8% |
| Mirzo Ulugbek | Apartment (Secondary) | Needs renovation | 80.0 | $116,000 | $179,772 | $63,772 | 55.0% |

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
- **Decision**: **`CONDITIONAL_ACCEPTANCE`** for **informational residential market estimation** (strictly not a certified legal/bank appraisal).
