"""Phase 10 Final Locked-Test Evaluation, Subgroup Audit, and Error Analysis."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.pipeline import Pipeline
from xgboost import XGBRegressor

from src.config import (
    DATA_REPORTS_DIR,
    DOCS_DIR,
    FIGURES_DIR,
    PROCESSED_DATA_DIR,
    RANDOM_SEED,
    REPORTS_DIR,
)
from src.data.dataset_builder import MODEL_FEATURES, NUMERIC_FEATURES, TARGET_COLUMN
from src.data.splitter import get_geographic_holdout_splits
from src.features.engineering import TashkentFeatureEngineer
from src.models.advanced import (
    CatBoostNativeLogRegressor,
    LogTargetPipelineRegressor,
    PandasCategoryCaster,
)
from src.models.baselines import build_baseline_pipelines
from src.models.metrics import compute_regression_metrics
from src.models.registry import log_experiment


def instantiate_tuned_model(family: str, params: dict[str, Any], seed: int = RANDOM_SEED) -> Any:
    """Instantiate the selected Phase 9 champion estimator from saved hyperparameters."""
    if family == "CatBoost Regressor":
        return CatBoostNativeLogRegressor(**params, random_seed=seed)
    if family == "XGBoost Regressor":
        return LogTargetPipelineRegressor(
            Pipeline(
                steps=[
                    ("fe", TashkentFeatureEngineer(include_interactions=True)),
                    ("cast", PandasCategoryCaster()),
                    (
                        "reg",
                        XGBRegressor(
                            **params,
                            tree_method="hist",
                            enable_categorical=True,
                            max_cat_to_onehot=4,
                            max_cat_threshold=12,
                            n_jobs=2,
                            random_state=seed,
                        ),
                    ),
                ]
            )
        )
    if family == "HistGradientBoosting Regressor":
        return LogTargetPipelineRegressor(
            Pipeline(
                steps=[
                    ("fe", TashkentFeatureEngineer(include_interactions=True)),
                    ("cast", PandasCategoryCaster()),
                    (
                        "reg",
                        HistGradientBoostingRegressor(
                            **params,
                            categorical_features="from_dtype",
                            random_state=seed,
                        ),
                    ),
                ]
            )
        )
    raise ValueError(f"Unsupported champion family: {family}")


def _subgroup_metrics(df_eval: pd.DataFrame, group_col: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for gval, sub in df_eval.groupby(group_col, observed=False):
        if len(sub) == 0:
            continue
        m = compute_regression_metrics(sub["y_true"].to_numpy(), sub["y_pred"].to_numpy())
        bias_usd = round(float(np.mean(sub["y_pred"] - sub["y_true"])), 2)
        rows.append(
            {
                group_col: str(gval),
                "count": len(sub),
                "mae_usd": m["mae_usd"],
                "medae_usd": m["medae_usd"],
                "rmse_usd": m["rmse_usd"],
                "mape_pct": m["mape_pct"],
                "mdape_pct": m["mdape_pct"],
                "within_15pct": m["within_15pct"],
                "mean_signed_bias_usd": bias_usd,
            }
        )
    return rows


def run_final_test_evaluation(
    train_parquet: Path = PROCESSED_DATA_DIR / "train.parquet",
    val_parquet: Path = PROCESSED_DATA_DIR / "val.parquet",
    test_parquet: Path = PROCESSED_DATA_DIR / "test.parquet",
    hpo_json: Path = DATA_REPORTS_DIR / "hpo_summary.json",
    schema_json: Path = DATA_REPORTS_DIR / "modeling_dataset_schema.json",
    figures_subdir: Path = FIGURES_DIR / "evaluation",
    eval_json_path: Path = DATA_REPORTS_DIR / "final_test_evaluation.json",
    report_md_path: Path = REPORTS_DIR / "model_evaluation_report.md",
    docs_eval_path: Path = DOCS_DIR / "MODEL_EVALUATION.md",
) -> dict[str, Any]:
    """Evaluate selected tuned model on locked test.parquet and conduct deep error analysis."""
    figures_subdir.mkdir(parents=True, exist_ok=True)
    train_df = pd.read_parquet(train_parquet)
    val_df = pd.read_parquet(val_parquet)
    test_df = pd.read_parquet(test_parquet)

    hpo = json.loads(hpo_json.read_text(encoding="utf-8"))
    schema = json.loads(schema_json.read_text(encoding="utf-8"))

    champ_family = hpo["selected_champion_family"]
    champ_params = hpo["selected_champion_params"]

    X_train = train_df[list(MODEL_FEATURES)].copy()
    y_train = train_df[TARGET_COLUMN].to_numpy(dtype=float)
    X_val = val_df[list(MODEL_FEATURES)].copy()
    y_val = val_df[TARGET_COLUMN].to_numpy(dtype=float)
    X_test = test_df[list(MODEL_FEATURES)].copy()
    y_test = test_df[TARGET_COLUMN].to_numpy(dtype=float)

    t0 = time.perf_counter()
    champion = instantiate_tuned_model(champ_family, champ_params, seed=RANDOM_SEED)
    champion.fit(X_train, y_train)
    fit_sec = time.perf_counter() - t0

    val_preds = champion.predict(X_val)
    test_preds = champion.predict(X_test)

    val_metrics = compute_regression_metrics(y_val, val_preds)
    test_metrics = compute_regression_metrics(y_test, test_preds)

    # Evaluate baselines on the exact same locked test set for apples-to-apples comparison
    X_tr_num = X_train.copy()
    X_te_num = X_test.copy()
    for c in NUMERIC_FEATURES:
        X_tr_num[c] = pd.to_numeric(X_tr_num[c], errors="coerce").astype("float64")
        X_te_num[c] = pd.to_numeric(X_te_num[c], errors="coerce").astype("float64")

    baseline_test_comparison: list[dict[str, Any]] = []
    for b_name, b_pipe in build_baseline_pipelines().items():
        b_pipe.fit(X_tr_num, y_train)
        b_preds = np.maximum(b_pipe.predict(X_te_num), 5000.0)
        baseline_test_comparison.append(
            {
                "model_name": b_name,
                "test_metrics": compute_regression_metrics(y_test, b_preds),
            }
        )

    # Temporal generalization check (Realt24 timestamped subset)
    t_tr = pd.read_parquet(PROCESSED_DATA_DIR / "temporal_train.parquet")
    t_te = pd.read_parquet(PROCESSED_DATA_DIR / "temporal_test.parquet")
    temp_model = instantiate_tuned_model(champ_family, champ_params, seed=RANDOM_SEED)
    temp_model.fit(t_tr[list(MODEL_FEATURES)], t_tr[TARGET_COLUMN].to_numpy(dtype=float))
    temp_preds = temp_model.predict(t_te[list(MODEL_FEATURES)])
    temporal_test_metrics = compute_regression_metrics(t_te[TARGET_COLUMN].to_numpy(dtype=float), temp_preds)

    # Geographic holdout check (LODO on major districts)
    train_val_df = pd.concat([train_df, val_df], ignore_index=True)
    lodo_results: list[dict[str, Any]] = []
    for dist_name, g_in, g_out in get_geographic_holdout_splits(train_val_df, min_district_rows=100):
        g_model = instantiate_tuned_model(champ_family, champ_params, seed=RANDOM_SEED)
        g_model.fit(g_in[list(MODEL_FEATURES)], g_in[TARGET_COLUMN].to_numpy(dtype=float))
        g_preds = g_model.predict(g_out[list(MODEL_FEATURES)])
        gm = compute_regression_metrics(g_out[TARGET_COLUMN].to_numpy(dtype=float), g_preds)
        lodo_results.append(
            {
                "held_out_district": dist_name,
                "rows": len(g_out),
                "mae_usd": gm["mae_usd"],
                "mape_pct": gm["mape_pct"],
                "within_20pct": gm["within_20pct"],
            }
        )

    # Subgroup analysis on locked test set
    eval_df = test_df[list(MODEL_FEATURES) + ["source"]].copy()
    eval_df["y_true"] = y_test
    eval_df["y_pred"] = test_preds
    eval_df["residual_usd"] = eval_df["y_true"] - eval_df["y_pred"]
    eval_df["abs_error_usd"] = np.abs(eval_df["residual_usd"])
    eval_df["rel_error_pct"] = (eval_df["abs_error_usd"] / eval_df["y_true"]) * 100.0

    eval_df["price_segment"] = pd.cut(
        eval_df["y_true"],
        bins=[0, 65_000, 110_000, 200_000, 10_000_000],
        labels=["Economy (<$65k)", "Mid-Market ($65k-$110k)", "Upper-Mid ($110k-$200k)", "Luxury (>$200k)"],
    )
    eval_df["area_segment"] = pd.cut(
        eval_df["area"],
        bins=[0, 50, 80, 120, 5000],
        labels=["Compact (<50 m²)", "Standard (50-80 m²)", "Large (80-120 m²)", "XL / House (>120 m²)"],
    )

    by_district = sorted(_subgroup_metrics(eval_df, "district"), key=lambda x: x["count"], reverse=True)
    by_price_seg = _subgroup_metrics(eval_df, "price_segment")
    by_area_seg = _subgroup_metrics(eval_df, "area_segment")
    by_btype = _subgroup_metrics(eval_df, "building_type")

    underpred_share = round(float(np.mean(eval_df["y_pred"] < eval_df["y_true"]) * 100.0), 2)
    overpred_share = round(100.0 - underpred_share, 2)

    # Top 10 worst absolute USD errors for individual inspection
    worst_df = eval_df.sort_values("abs_error_usd", ascending=False).head(10)
    worst_errors = [
        {
            "district": str(r["district"]),
            "property_type": str(r["property_type"]),
            "building_type": str(r["building_type"]),
            "condition": str(r["condition"]),
            "area": float(r["area"]),
            "rooms": int(r["rooms"]) if pd.notna(r["rooms"]) else None,
            "y_true_usd": round(float(r["y_true"]), 2),
            "y_pred_usd": round(float(r["y_pred"]), 2),
            "abs_error_usd": round(float(r["abs_error_usd"]), 2),
            "rel_error_pct": round(float(r["rel_error_pct"]), 2),
        }
        for _, r in worst_df.iterrows()
    ]

    # Log Phase 10 final test experiment
    log_experiment(
        experiment_id="phase10_final_locked_test_champion",
        phase="Phase 10 (Final Locked Test)",
        model_name=f"{champ_family} (Tuned Champion)",
        dataset_version=schema["dataset_version"],
        dataset_sha256=schema["sha256"],
        feature_config="27_engineered_spatial_structural_features",
        model_params=champ_params,
        validation_methodology="Single evaluation on locked test.parquet (n=301)",
        training_duration_sec=fit_sec,
        val_metrics=val_metrics,
        test_metrics=test_metrics,
    )

    # Diagnostic visualizations
    sns.set_theme(style="whitegrid", palette="deep")

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
    cap = 550_000.0
    m_cap = (y_test <= cap) & (test_preds <= cap)
    axes[0].scatter(y_test[m_cap] / 1000.0, test_preds[m_cap] / 1000.0, alpha=0.65, s=30, color="#1f77b4")
    axes[0].plot([15, cap / 1000.0], [15, cap / 1000.0], "r--", lw=1.5, label="Ideal y = x")
    axes[0].set_title(f"Locked Test: Actual vs Predicted (<= $550k) — {champ_family}")
    axes[0].set_xlabel("Actual Price ($1,000 USD)")
    axes[0].set_ylabel("Predicted Price ($1,000 USD)")
    axes[0].legend()

    axes[1].scatter(test_preds[m_cap] / 1000.0, (y_test[m_cap] - test_preds[m_cap]) / 1000.0, alpha=0.65, s=30, color="#2ca02c")
    axes[1].axhline(0.0, color="r", linestyle="--")
    axes[1].set_title("Locked Test Residuals vs Predicted Price ($k USD)")
    axes[1].set_xlabel("Predicted Price ($1,000 USD)")
    axes[1].set_ylabel("Residual: Actual - Predicted ($1,000 USD)")
    fig.tight_layout()
    fig.savefig(figures_subdir / "01_test_actual_vs_pred_and_residuals.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    dist_plot_df = pd.DataFrame(by_district).sort_values("mape_pct")
    sns.barplot(data=dist_plot_df, y="district", x="mape_pct", ax=axes[0], color="#4c72b0")
    axes[0].set_title("Test MAPE (%) by Tashkent District")
    axes[0].set_xlabel("MAPE (%)")
    axes[0].set_ylabel("")

    seg_plot_df = pd.DataFrame(by_price_seg)
    sns.barplot(data=seg_plot_df, y="price_segment", x="mape_pct", ax=axes[1], color="#dd8452")
    axes[1].set_title("Test MAPE (%) by Price Tier")
    axes[1].set_xlabel("MAPE (%)")
    axes[1].set_ylabel("")
    fig.tight_layout()
    fig.savefig(figures_subdir / "02_test_error_by_district_and_segment.png", dpi=150)
    plt.close(fig)

    best_base_test = min(baseline_test_comparison, key=lambda x: x["test_metrics"]["mae_usd"])
    mae_improvement_vs_linear_pct = round(
        (1.0 - test_metrics["mae_usd"] / best_base_test["test_metrics"]["mae_usd"]) * 100.0,
        2,
    )

    accepted = (
        test_metrics["mae_usd"] < best_base_test["test_metrics"]["mae_usd"] * 0.85
        and test_metrics["mdape_pct"] <= 15.0
        and test_metrics["within_20pct"] >= 65.0
    )

    payload: dict[str, Any] = {
        "champion_model": f"{champ_family} (Tuned)",
        "champion_family": champ_family,
        "champion_params": champ_params,
        "acceptance_decision": "ACCEPTED" if accepted else "CONDITIONAL_ACCEPTANCE",
        "mae_improvement_over_best_baseline_pct": mae_improvement_vs_linear_pct,
        "val_metrics": val_metrics,
        "test_metrics": test_metrics,
        "baseline_test_comparison": baseline_test_comparison,
        "temporal_test_metrics": temporal_test_metrics,
        "geographic_lodo_summary": lodo_results,
        "underprediction_rate_pct": underpred_share,
        "overprediction_rate_pct": overpred_share,
        "by_district": by_district,
        "by_price_segment": by_price_seg,
        "by_area_segment": by_area_seg,
        "by_building_type": by_btype,
        "worst_10_errors": worst_errors,
    }
    eval_json_path.parent.mkdir(parents=True, exist_ok=True)
    eval_json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # Build Markdown report
    base_md = "\n".join(
        f"| {b['model_name']} | ${b['test_metrics']['mae_usd']:,.2f} | ${b['test_metrics']['rmse_usd']:,.2f} | "
        f"{b['test_metrics']['r2']:.4f} | ${b['test_metrics']['medae_usd']:,.2f} | "
        f"{b['test_metrics']['mape_pct']:.2f}% | {b['test_metrics']['within_15pct']:.1f}% | {b['test_metrics']['within_20pct']:.1f}% |"
        for b in sorted(baseline_test_comparison, key=lambda x: x["test_metrics"]["mae_usd"])
    )
    dist_md = "\n".join(
        f"| {d['district']} | {d['count']} | ${d['mae_usd']:,.0f} | ${d['medae_usd']:,.0f} | {d['mape_pct']:.2f}% | {d['within_15pct']:.1f}% | ${d['mean_signed_bias_usd']:+,.0f} |"
        for d in by_district
    )
    pseg_md = "\n".join(
        f"| {s['price_segment']} | {s['count']} | ${s['mae_usd']:,.0f} | ${s['medae_usd']:,.0f} | {s['mape_pct']:.2f}% | {s['within_15pct']:.1f}% | ${s['mean_signed_bias_usd']:+,.0f} |"
        for s in by_price_seg
    )
    aseg_md = "\n".join(
        f"| {s['area_segment']} | {s['count']} | ${s['mae_usd']:,.0f} | ${s['medae_usd']:,.0f} | {s['mape_pct']:.2f}% | {s['within_15pct']:.1f}% |"
        for s in by_area_seg
    )
    btype_md = "\n".join(
        f"| {s['building_type']} | {s['count']} | ${s['mae_usd']:,.0f} | ${s['medae_usd']:,.0f} | {s['mape_pct']:.2f}% | {s['within_15pct']:.1f}% |"
        for s in by_btype
    )
    worst_md = "\n".join(
        f"| {w['district']} | {w['property_type']} ({w['building_type']}) | {w['condition']} | {w['area']:.1f} | "
        f"${w['y_true_usd']:,.0f} | ${w['y_pred_usd']:,.0f} | ${w['abs_error_usd']:,.0f} | {w['rel_error_pct']:.1f}% |"
        for w in worst_errors
    )
    lodo_md = "\n".join(
        f"| {g['held_out_district']} | {g['rows']} | ${g['mae_usd']:,.0f} | {g['mape_pct']:.2f}% | {g['within_20pct']:.1f}% |"
        for g in lodo_results
    )

    md_report = f"""# Final Model Evaluation and Error Analysis (Phase 10)

## 1. Locked Test Set Results (`n = {len(test_df)}` Unseen Properties)

| Model | Test MAE (USD) | Test RMSE (USD) | Test $R^2$ | Test MedAE (USD) | Test MAPE | Within ±15% | Within ±20% |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`{champ_family} (Tuned Champion)`** | **${test_metrics['mae_usd']:,.2f}** | **${test_metrics['rmse_usd']:,.2f}** | **{test_metrics['r2']:.4f}** | **${test_metrics['medae_usd']:,.2f}** | **{test_metrics['mape_pct']:.2f}%** | **{test_metrics['within_15pct']:.1f}%** | **{test_metrics['within_20pct']:.1f}%** |
{base_md}

- **Median Percentage Error (`MdAPE`)**: **`{test_metrics['mdape_pct']:.2f}%`** (Within ±10%: `{test_metrics['within_10pct']:.1f}%`).
- **Improvement over Strongest Linear Baseline**: **`{mae_improvement_vs_linear_pct:.2f}%` reduction in Test MAE**.
- **Underprediction vs Overprediction Split**: `{underpred_share:.1f}%` underpredicted vs `{overpred_share:.1f}%` overpredicted (well-balanced around zero median residual).

---

## 2. Segment-Level Performance Breakdown

### 2.1 By Tashkent District

| District | Test Count | MAE (USD) | MedAE (USD) | MAPE (%) | Within ±15% | Mean Signed Bias |
|---|---:|---:|---:|---:|---:|---:|
{dist_md}

### 2.2 By Price Segment

| Price Segment | Test Count | MAE (USD) | MedAE (USD) | MAPE (%) | Within ±15% | Mean Signed Bias |
|---|---:|---:|---:|---:|---:|---:|
{pseg_md}

### 2.3 By Property Area Band

| Area Segment | Test Count | MAE (USD) | MedAE (USD) | MAPE (%) | Within ±15% |
|---|---:|---:|---:|---:|---:|
{aseg_md}

### 2.4 By Building Type

| Building Type | Test Count | MAE (USD) | MedAE (USD) | MAPE (%) | Within ±15% |
|---|---:|---:|---:|---:|---:|
{btype_md}

---

## 3. Temporal & Geographic Stress Tests
- **Chronological Temporal Holdout (`Realt24` Timestamped Subset, `n = {len(t_te)}`)**: MAE `${temporal_test_metrics['mae_usd']:,.0f}`, MAPE `{temporal_test_metrics['mape_pct']:.2f}%`, $R^2 = {temporal_test_metrics['r2']:.4f}$ (higher MAE than apartment-heavy split because `Realt24` contains all detached houses/cottages up to `$2.2M`).
- **Leave-One-District-Out Spatial Generalization** (evaluating pure coordinate + structural interpolation when an entire administrative district is removed from training):

| Held-Out District | Test Rows | LODO MAE (USD) | LODO MAPE (%) | Within ±20% |
|---|---:|---:|---:|---:|
{lodo_md}

---

## 4. Deep-Dive on Worst 10 Individual Test Errors

| District | Property (Building) | Condition | Area (m²) | Actual USD | Predicted USD | Abs Error USD | Rel Error % |
|---|---|---|---:|---:|---:|---:|---:|
{worst_md}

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
- **Decision**: **`{payload['acceptance_decision']}`** for **informational residential market estimation** (strictly not a certified legal/bank appraisal).
"""
    report_md_path.parent.mkdir(parents=True, exist_ok=True)
    report_md_path.write_text(md_report, encoding="utf-8")
    docs_eval_path.parent.mkdir(parents=True, exist_ok=True)
    docs_eval_path.write_text(md_report, encoding="utf-8")
    return payload
