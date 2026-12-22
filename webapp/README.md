---
title: Tashkent Real Estate Price Prediction
emoji: 🏙️
colorFrom: blue
colorTo: green
sdk: static
pinned: false
short_description: ML property valuation across 12 Tashkent districts
---

# Tashkent Real Estate Price Prediction

Interactive browser demo built from the cleaned 3,133-listing Tashkent residential dataset, with conformal prediction intervals, local factor attribution, and an interactive spatial map.

Full CatBoost + TreeSHAP + FastAPI + Streamlit source code: https://github.com/abbosov1/tashkent-real-estate-price-predict

[Regional experiment](https://abbosov-tashkent-real-estate.static.hf.space/regional.html) uses only public aggregate coefficients. A separate robust regression estimates apartment asking prices from a dated OLX snapshot. See the evaluation and limitations in the demo.
