# Model Uncertainty Calibration and Reliability Report (Phase 12)

## 1. Methodology: Locally-Adaptive Split Conformal Prediction
- Real estate errors scale multiplicatively with property price and vary with local market heterogeneity (detached houses vs standard 2-room apartments).
- We fit a local log-residual spread estimator $\hat{s}(x)$ on 5-fold out-of-fold residuals inside `train.parquet` (`n = 1,394`), then compute normalized nonconformity scores $\alpha_i = |\log y_i - \log \hat{y}_i| / \hat{s}(x_i)$ on the **held-out calibration split (`val.parquet`, `n = 300`)** using finite-sample conformal quantiles $\lceil (n_{cal} + 1)(1 - \alpha) \rceil$.
- **Zero Fake Confidence Percentages**: We never fabricate arbitrary `"94% confident"` scores. Instead, we return empirically calibrated **80% and 90% USD prediction intervals** alongside a qualitative **Reliability Tier** (`High` / `Moderate` / `Low`) derived from district training support, input completeness, and $k$-NN feature-space distance.

---

## 2. Empirical Coverage on Untouched Locked Test Set (`n = 301`)

| Nominal Target | Actual Test Coverage | Median Interval Width (USD) | Mean Interval Width (USD) |
|---:|---:|---:|---:|
| **80.0%** | **`82.06%`** | `$28,075` | `$60,943` |
| **90.0%** | **`90.37%`** | `$40,693` | `$89,867` |

---

## 3. Subgroup Coverage by Tashkent District

| District | Test Count | 80% Interval Coverage | 90% Interval Coverage | Median 80% Width | Median 90% Width |
|---|---:|---:|---:|---:|---:|
| Yashnobod | 84 | 84.5% | 90.5% | $23,151 | $33,505 |
| Mirzo Ulugbek | 67 | 80.6% | 88.1% | $41,732 | $60,733 |
| Mirabad | 42 | 95.2% | 97.6% | $27,759 | $40,089 |
| Yunusobod | 24 | 66.7% | 79.2% | $36,983 | $53,536 |
| Bektemir | 20 | 75.0% | 85.0% | $13,698 | $19,756 |
| Yakkasaroy | 19 | 84.2% | 94.7% | $65,805 | $96,526 |
| Chilonzor | 12 | 83.3% | 100.0% | $22,823 | $33,014 |
| Sergeli | 9 | 77.8% | 88.9% | $35,633 | $52,194 |
| Shayxontohur | 8 | 62.5% | 75.0% | $112,242 | $168,741 |
| Yangihayot | 6 | 100.0% | 100.0% | $24,004 | $34,722 |
| Olmazor | 5 | 60.0% | 100.0% | $44,842 | $65,102 |
| Uchtepa | 5 | 80.0% | 100.0% | $15,121 | $21,822 |

---

## 4. Subgroup Coverage by Price Segment

| Price Segment | Test Count | 80% Interval Coverage | 90% Interval Coverage | Mean 80% Width | Mean 90% Width |
|---|---:|---:|---:|---:|---:|
| Economy (<$65k) | 56 | 69.6% | 83.9% | $22,732 | $33,137 |
| Mid-Market ($65k-$110k) | 158 | 88.0% | 94.3% | $31,896 | $46,420 |
| Upper-Mid ($110k-$200k) | 73 | 79.5% | 89.0% | $94,140 | $142,071 |
| Luxury (>$200k) | 14 | 78.6% | 78.6% | $368,510 | $534,910 |

---

## 5. Honest Appraisal Disclaimer
All point estimates and conformal intervals reflect statistical asking-price distributions from public residential listings and **do not constitute a formal bank, tax, or legal property appraisal**.
