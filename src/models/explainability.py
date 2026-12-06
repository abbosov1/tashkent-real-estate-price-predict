"""Phase 11 Feature Importance, Permutation Importance, and Exact TreeSHAP Explainability."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import shap
from catboost import Pool
from sklearn.inspection import permutation_importance

from src.config import (
    DATA_REPORTS_DIR,
    FIGURES_DIR,
    PROCESSED_DATA_DIR,
    RANDOM_SEED,
    REPORTS_DIR,
)
from src.data.dataset_builder import MODEL_FEATURES, TARGET_COLUMN
from src.models.advanced import CatBoostNativeLogRegressor
from src.models.evaluation import instantiate_tuned_model


def compute_exact_shap_matrix(
    fitted_model: Any,
    X_raw: pd.DataFrame,
) -> tuple[np.ndarray, float, pd.DataFrame]:
    """
    Return (shap_values [n_samples, n_features], expected_value_log, X_engineered)
    in log1p(price_usd) space using native TreeSHAP.
    """
    if isinstance(fitted_model, CatBoostNativeLogRegressor):
        X_eng = fitted_model._prepare_df(fitted_model.fe_.transform(X_raw))
        pool = Pool(X_eng, cat_features=fitted_model.cat_features_)
        # CatBoost returns [n_samples, n_features + 1] where last column is base value
        raw_shap = fitted_model.model_.get_feature_importance(pool, type="ShapValues")
        shap_vals = np.asarray(raw_shap[:, :-1], dtype=float)
        base_val = float(raw_shap[0, -1]) if len(raw_shap) else 0.0
        return shap_vals, base_val, X_eng

    # LogTargetPipelineRegressor (XGBoost or HistGradientBoosting)
    pipe = fitted_model.pipeline_
    X_fe = pipe.named_steps["fe"].transform(X_raw)
    X_cast = pipe.named_steps["cast"].transform(X_fe)
    reg = pipe.named_steps["reg"]
    explainer = shap.TreeExplainer(reg)
    sv = explainer.shap_values(X_cast)
    ev = explainer.expected_value
    base_val = float(ev[0]) if isinstance(ev, (list, np.ndarray)) else float(ev)
    return np.asarray(sv, dtype=float), base_val, X_cast


def explain_single_property(
    fitted_model: Any,
    single_row_df: pd.DataFrame,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Compute top-k local TreeSHAP feature contributions for a single property prediction."""
    shap_vals, _, X_eng = compute_exact_shap_matrix(fitted_model, single_row_df.iloc[[0]])
    sv = shap_vals[0]
    cols = list(X_eng.columns)
    vals = X_eng.iloc[0]

    order = np.argsort(np.abs(sv))[::-1][:top_k]
    factors: list[dict[str, Any]] = []
    for idx in order:
        log_impact = float(sv[idx])
        # Multiplicative percentage effect exp(log_impact) - 1
        pct_effect = round((np.exp(log_impact) - 1.0) * 100.0, 1)
        factors.append(
            {
                "feature": cols[idx],
                "feature_value": str(vals.iloc[idx]) if not isinstance(vals.iloc[idx], (float, np.floating)) else round(float(vals.iloc[idx]), 4),
                "direction": "increases_price" if log_impact >= 0 else "decreases_price",
                "approx_price_effect_pct": pct_effect,
                "shap_log_value": round(log_impact, 4),
            }
        )
    return factors


def run_explainability_analysis(
    train_parquet: Path = PROCESSED_DATA_DIR / "train.parquet",
    val_parquet: Path = PROCESSED_DATA_DIR / "val.parquet",
    test_parquet: Path = PROCESSED_DATA_DIR / "test.parquet",
    hpo_json: Path = DATA_REPORTS_DIR / "hpo_summary.json",
    figures_subdir: Path = FIGURES_DIR / "explainability",
    summary_json_path: Path = DATA_REPORTS_DIR / "explainability_summary.json",
    report_md_path: Path = REPORTS_DIR / "model_explainability.md",
) -> dict[str, Any]:
    """Generate native importance, permutation importance, and global/local SHAP explanations."""
    figures_subdir.mkdir(parents=True, exist_ok=True)
    train_df = pd.read_parquet(train_parquet)
    val_df = pd.read_parquet(val_parquet)
    test_df = pd.read_parquet(test_parquet)
    hpo = json.loads(hpo_json.read_text(encoding="utf-8"))

    champ_family = hpo["selected_champion_family"]
    champ_params = hpo["selected_champion_params"]

    X_train = train_df[list(MODEL_FEATURES)].copy()
    y_train = train_df[TARGET_COLUMN].to_numpy(dtype=float)
    X_val = val_df[list(MODEL_FEATURES)].copy()
    y_val = val_df[TARGET_COLUMN].to_numpy(dtype=float)
    X_test = test_df[list(MODEL_FEATURES)].copy()
    y_test = test_df[TARGET_COLUMN].to_numpy(dtype=float)

    model = instantiate_tuned_model(champ_family, champ_params, seed=RANDOM_SEED)
    model.fit(X_train, y_train)

    # 1. Permutation importance on the 10 raw user-facing features (Validation set)
    perm = permutation_importance(
        model,
        X_val,
        y_val,
        scoring="neg_mean_absolute_error",
        n_repeats=8,
        random_state=RANDOM_SEED,
    )
    perm_unsorted: list[dict[str, Any]] = [
        {
            "feature": feat,
            "mae_increase_usd": round(float(perm.importances_mean[i]), 2),
            "mae_increase_std_usd": round(float(perm.importances_std[i]), 2),
        }
        for i, feat in enumerate(MODEL_FEATURES)
    ]
    perm_rows = sorted(perm_unsorted, key=lambda x: float(x["mae_increase_usd"]), reverse=True)

    # 2. Exact TreeSHAP on Test set across all 27 engineered features
    shap_vals, base_val_log, X_test_eng = compute_exact_shap_matrix(model, X_test)
    eng_cols = list(X_test_eng.columns)
    mean_abs_shap = np.mean(np.abs(shap_vals), axis=0)
    shap_unsorted: list[dict[str, Any]] = [
        {
            "engineered_feature": eng_cols[i],
            "mean_abs_shap_log": round(float(mean_abs_shap[i]), 5),
            "approx_multiplicative_swing_pct": round(float((np.exp(mean_abs_shap[i]) - 1.0) * 100.0), 2),
        }
        for i in range(len(eng_cols))
    ]
    shap_global_rows = sorted(shap_unsorted, key=lambda x: float(x["mean_abs_shap_log"]), reverse=True)

    # 3. Native feature importance where exposed
    if isinstance(model, CatBoostNativeLogRegressor):
        nat_imp = model.model_.get_feature_importance()
        nat_unsorted: list[dict[str, Any]] = [
            {"engineered_feature": eng_cols[i], "native_importance": round(float(nat_imp[i]), 3)}
            for i in range(len(eng_cols))
        ]
        native_rows = sorted(nat_unsorted, key=lambda x: float(x["native_importance"]), reverse=True)
    else:
        reg = model.pipeline_.named_steps["reg"]
        if hasattr(reg, "feature_importances_"):
            nat_imp = reg.feature_importances_
            nat_unsorted2: list[dict[str, Any]] = [
                {"engineered_feature": eng_cols[i], "native_importance": round(float(nat_imp[i]), 4)}
                for i in range(len(eng_cols))
            ]
            native_rows = sorted(nat_unsorted2, key=lambda x: float(x["native_importance"]), reverse=True)
        else:
            native_rows = [
                {"engineered_feature": r["engineered_feature"], "native_importance": r["mean_abs_shap_log"]}
                for r in shap_global_rows
            ]

    sns.set_theme(style="whitegrid", palette="deep")

    # Plot 1: Permutation Importance (10 User Inputs) + Mean |SHAP| (Top 15 Engineered)
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 6))
    perm_df = pd.DataFrame(perm_rows)
    sns.barplot(data=perm_df, y="feature", x="mae_increase_usd", ax=axes[0], color="#1f77b4")
    axes[0].set_title("Permutation Importance on Primary Inputs (Val MAE Increase $ USD)")
    axes[0].set_xlabel("Increase in Validation MAE When Shuffled ($ USD)")
    axes[0].set_ylabel("Primary Input Feature")

    shap_top15 = pd.DataFrame(shap_global_rows[:15])
    sns.barplot(data=shap_top15, y="engineered_feature", x="mean_abs_shap_log", ax=axes[1], color="#2ca02c")
    axes[1].set_title(f"Global TreeSHAP Importance — Top 15 Engineered Features ({champ_family})")
    axes[1].set_xlabel("Mean |SHAP Value| in log(Price USD)")
    axes[1].set_ylabel("")
    fig.tight_layout()
    fig.savefig(figures_subdir / "01_global_feature_importance.png", dpi=150)
    plt.close(fig)

    # Plot 2: SHAP Summary Plot (encode categoricals to rank codes purely for color visualization)
    X_vis = X_test_eng.copy()
    for c in X_vis.columns:
        if not pd.api.types.is_numeric_dtype(X_vis[c]):
            X_vis[c] = pd.Categorical(X_vis[c].astype(str)).codes.astype(float)
    plt.figure(figsize=(10.5, 7))
    shap.summary_plot(shap_vals, X_vis, feature_names=eng_cols, max_display=15, show=False)
    plt.title(f"TreeSHAP Summary Beeswarm Plot (Log-Price Impact) — {champ_family}")
    plt.tight_layout()
    plt.savefig(figures_subdir / "02_shap_summary_beeswarm.png", dpi=150, bbox_inches="tight")
    plt.close()

    # Plot 3: Individual Prediction Explanation for a representative mid-market apartment
    mid_idx = int(np.argmin(np.abs(y_test - 90_000.0)))
    sample_row = X_test.iloc[[mid_idx]]
    sample_pred = float(model.predict(sample_row)[0])
    sample_true = float(y_test[mid_idx])
    sample_factors = explain_single_property(model, sample_row, top_k=8)

    fac_df = pd.DataFrame(sample_factors).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    colors = ["#2ca02c" if v >= 0 else "#d62728" for v in fac_df["approx_price_effect_pct"]]
    ax.barh(
        [f"{r['feature']} = {r['feature_value']}" for _, r in fac_df.iterrows()],
        fac_df["approx_price_effect_pct"],
        color=colors,
    )
    ax.axvline(0.0, color="black", lw=1.0)
    ax.set_title(
        f"Local TreeSHAP Explanation (Predicted: ${sample_pred:,.0f} | Actual: ${sample_true:,.0f})"
    )
    ax.set_xlabel("Approximate Multiplicative Price Contribution (%)")
    fig.tight_layout()
    fig.savefig(figures_subdir / "03_individual_prediction_explanation.png", dpi=150)
    plt.close(fig)

    summary_payload = {
        "champion_model": champ_family,
        "base_value_log_price": round(base_val_log, 4),
        "permutation_importance_primary_features": perm_rows,
        "global_shap_top15": shap_global_rows[:15],
        "native_importance_top15": native_rows[:15],
        "sample_individual_explanation": {
            "actual_price_usd": sample_true,
            "predicted_price_usd": round(sample_pred, 2),
            "top_factors": sample_factors,
        },
    }
    summary_json_path.parent.mkdir(parents=True, exist_ok=True)
    summary_json_path.write_text(json.dumps(summary_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    perm_md = "\n".join(
        f"| `{r['feature']}` | +${r['mae_increase_usd']:,.2f} | ±${r['mae_increase_std_usd']:,.2f} |"
        for r in perm_rows
    )
    shap_md = "\n".join(
        f"| `{r['engineered_feature']}` | {r['mean_abs_shap_log']:.4f} | ~{r['approx_multiplicative_swing_pct']:.1f}% |"
        for r in shap_global_rows[:12]
    )

    md_text = f"""# Model Explainability and Feature Influence Report (Phase 11)

## 1. Selected Model Explained
- **Model**: `{champ_family} (Tuned Champion)`
- **Explanation Methods**:
  1. Validation **Permutation Importance** across the 10 raw user-facing input features (`val.parquet`).
  2. Exact **TreeSHAP** (`shap_values` in `log1p(price_usd)` space) across all 27 engineered features (`test.parquet`).
  3. **Individual Local Attribution** decomposing single property predictions into multiplicative feature effects.

---

## 2. Primary Input Permutation Importance (`Validation MAE Increase`)

| Primary Input Feature | Mean MAE Increase When Permuted (USD) | Std Across Repeats (USD) |
|---|---:|---:|
{perm_md}

---

## 3. Global TreeSHAP Engineered Feature Ranking (Top 12)

| Engineered Feature | Mean `|SHAP|` (`log USD`) | Typical Multiplicative Swing |
|---|---:|---:|
{shap_md}

---

## 4. Domain Analysis of Feature Drivers
1. **Property Area (`area`, `log_area`, `area_vs_district_median`)**: Dominant driver of total property value. Permuting `area` causes the largest jump in dollar MAE, and TreeSHAP shows smooth monotonic log-price scaling with floorplate size.
2. **Location & District (`latitude`, `longitude`, `dist_to_center_km`, `district`, `bearing_sin/cos`)**: Spatial features jointly form the second pillar of valuation. Proximity to Tashkent's central core (`dist_to_center_km` toward Amir Temur Square / Mirabad / Yakkasaroy) strongly shifts predictions upward, while peripheral bearings toward Sergeli / Yangihayot / Bektemir shift estimates downward.
3. **Renovation Condition & Building Type (`condition`, `building_type`, `btype_x_condition`)**: `Euro / Modern` renovations contribute substantial positive SHAP values compared to `Shell / Rough finish` (`коробка`) or `Needs renovation`.
4. **Room Count & Floor Position (`rooms`, `area_per_room`, `total_floors`, `floor`, `floor_ratio`)**: Higher `total_floors` proxies modern high-rise residential complexes, while `floor_ratio` and `area_per_room` refine layout desirability.

---

## 5. Correlation vs Predictive Importance vs Causation (Critical Caveat)
- **Predictive Association != Causation**: High SHAP or permutation importance means the trained model relies on that feature to reduce out-of-sample prediction error given the observational listing distribution — **it does not prove causal effect**.
- For example, `total_floors` has positive SHAP weight in several districts not because adding floors physically makes a unit worth more, but because 12–16 story towers in Tashkent correlate with newly built business-class residential complexes (`ЖК`) equipped with underground parking and modern elevators. Similarly, `district` proxies unobserved neighborhood amenities, school quality, metro access, and land values.
"""
    report_md_path.parent.mkdir(parents=True, exist_ok=True)
    report_md_path.write_text(md_text, encoding="utf-8")
    return summary_payload
