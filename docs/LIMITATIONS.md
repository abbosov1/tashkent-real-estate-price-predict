# Project Limitations & Responsible Use Risks

1. **Asking Prices vs Closing Transaction Prices**:
   Public real estate portals in Uzbekistan list seller/agency **asking prices**, not notarized closing prices from cadastral registries. Actual negotiated sale prices in Tashkent typically differ by 3–8% from listed prices.
2. **Detached Houses & Missing Land Plot Area (`сотки`)**:
   While the dataset is predominantly apartments (`2,997` of `3,133` cleaned records), the `131` detached houses (`House`) do not include land-lot acreage (`сотки`) in the unified schema. Because land value dominates house pricing in central Tashkent districts, detached houses exhibit substantially larger dollar errors (`RMSE` sensitivity) and bounded tree extrapolation above `$400,000`. The v1.1.0 serving layer now abstains for House and Townhouse rather than assigning marginal intervals to those sparse categories. The historical category totals are 2,997 Apartment, 131 House and 5 remaining Townhouse records, not independent group counts; the calibration report does not establish property-type coverage.
3. **District Sample Imbalance**:
   Listing density reflects organic portal supply (`Yashnobod`: 556, `Mirzo Ulugbek`: 449, `Mirabad`: 287 vs `Yangihayot`: 27, `Olmazor`: 36, `Uchtepa`: 37). Estimates in `< 40`-sample peripheral districts carry wider statistical uncertainty, explicitly surfaced in the reliability explanation.
4. **Source & Temporal Scope**:
   Data represents a single-point-in-time market snapshot (`December 2026`) from two legally permitted portals (`Tashkent Etagi` and `Realt24.uz`). Macroeconomic shifts, mortgage rate changes, or currency movements require periodic retraining and CBU exchange-rate refreshes.
5. **Not a Certified Appraisal**:
   Predictions and conformal intervals are statistical estimates for informational and portfolio demonstration purposes only and **must not** be used as certified bank, tax, insurance, or legal appraisals.
