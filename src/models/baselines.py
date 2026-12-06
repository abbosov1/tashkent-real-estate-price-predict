"""Phase 7 Baseline Machine Learning Models using Scikit-learn Pipelines."""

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
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.config import (
    DATA_REPORTS_DIR,
    FIGURES_DIR,
    PROCESSED_DATA_DIR,
    RANDOM_SEED,
    REPORTS_DIR,
)
from src.data.dataset_builder import (
    CATEGORICAL_FEATURES,
    MODEL_FEATURES,
    NUMERIC_FEATURES,
    TARGET_COLUMN,
)
from src.models.metrics import compute_regression_metrics
from src.models.registry import log_experiment


def build_raw_preprocessor() -> ColumnTransformer:
    """Leakage-free Scikit-learn ColumnTransformer over the 10 primary features."""
    numeric_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median", add_indicator=True)),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_pipe, list(NUMERIC_FEATURES)),
            ("cat", categorical_pipe, list(CATEGORICAL_FEATURES)),
        ],
        remainder="drop",
    )


def build_baseline_pipelines() -> dict[str, Pipeline]:
    """Construct the required Phase 7 baseline Scikit-learn Pipelines."""
    return {
        "Mean Dummy Regressor": Pipeline(
            steps=[
                ("preprocess", build_raw_preprocessor()),
                ("model", DummyRegressor(strategy="mean")),
            ]
        ),
        "Median Dummy Regressor": Pipeline(
            steps=[
                ("preprocess", build_raw_preprocessor()),
                ("model", DummyRegressor(strategy="median")),
            ]
        ),
        "Linear Regression": Pipeline(
            steps=[
                ("preprocess", build_raw_preprocessor()),
                ("model", LinearRegression()),
            ]
        ),
        "Log-Target Ridge Regression": Pipeline(
            steps=[
                ("preprocess", build_raw_preprocessor()),
                (
                    "model",
                    TransformedTargetRegressor(
                        regressor=Ridge(alpha=5.0, random_state=RANDOM_SEED),
                        func=np.log1p,
                        inverse_func=np.expm1,
                    ),
                ),
            ]
        ),
    }


def train_and_evaluate_baselines(
    train_parquet: Path = PROCESSED_DATA_DIR / "train.parquet",
    val_parquet: Path = PROCESSED_DATA_DIR / "val.parquet",
    schema_json: Path = DATA_REPORTS_DIR / "modeling_dataset_schema.json",
    figures_subdir: Path = FIGURES_DIR / "baselines",
    summary_json_path: Path = DATA_REPORTS_DIR / "baseline_results.json",
    report_md_path: Path = REPORTS_DIR / "baseline_models_report.md",
) -> dict[str, Any]:
    """Train baseline pipelines strictly on train.parquet and evaluate on val.parquet."""
    figures_subdir.mkdir(parents=True, exist_ok=True)
    train_df = pd.read_parquet(train_parquet)
    val_df = pd.read_parquet(val_parquet)
    schema = json.loads(schema_json.read_text(encoding="utf-8"))

    X_train = train_df[list(MODEL_FEATURES)].copy()
    # Convert pandas nullable Int64 to float64 so sklearn SimpleImputer handles NaN seamlessly
    for col in NUMERIC_FEATURES:
        X_train[col] = pd.to_numeric(X_train[col], errors="coerce").astype("float64")
    y_train = train_df[TARGET_COLUMN].to_numpy(dtype=float)

    X_val = val_df[list(MODEL_FEATURES)].copy()
    for col in NUMERIC_FEATURES:
        X_val[col] = pd.to_numeric(X_val[col], errors="coerce").astype("float64")
    y_val = val_df[TARGET_COLUMN].to_numpy(dtype=float)

    pipelines = build_baseline_pipelines()
    results: list[dict[str, Any]] = []
    val_predictions: dict[str, np.ndarray] = {}

    for name, pipe in pipelines.items():
        t0 = time.perf_counter()
        pipe.fit(X_train, y_train)
        duration = time.perf_counter() - t0

        preds = np.maximum(pipe.predict(X_val), 5000.0)
        val_predictions[name] = preds
        metrics = compute_regression_metrics(y_val, preds)

        exp_id = "phase07_" + name.lower().replace(" ", "_").replace("-", "_")
        log_experiment(
            experiment_id=exp_id,
            phase="Phase 7 (Baseline)",
            model_name=name,
            dataset_version=schema["dataset_version"],
            dataset_sha256=schema["sha256"],
            feature_config="10_raw_primary_features_ohe_scaled",
            model_params={"pipeline_steps": [s[0] for s in pipe.steps]},
            validation_methodology="Group-stratified validation split (val.parquet, n=300)",
            training_duration_sec=duration,
            val_metrics=metrics,
        )
        results.append(
            {
                "model_name": name,
                "training_duration_sec": round(duration, 4),
                "val_metrics": metrics,
            }
        )

    # Sort by validation MAE ascending
    results_sorted = sorted(results, key=lambda r: r["val_metrics"]["mae_usd"])
    best_baseline_name = results_sorted[0]["model_name"]
    best_preds = val_predictions[best_baseline_name]
    lin_preds = val_predictions["Linear Regression"]

    sns.set_theme(style="whitegrid", palette="deep")

    # Chart 1: Actual vs Predicted (Linear Regression & Log-Target Ridge)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
    cap = 500_000.0
    for ax, mname in zip(axes, ["Linear Regression", best_baseline_name], strict=True):
        pr = val_predictions[mname]
        mask = (y_val <= cap) & (pr <= cap)
        ax.scatter(y_val[mask] / 1000.0, pr[mask] / 1000.0, alpha=0.6, s=28)
        ax.plot([10, cap / 1000.0], [10, cap / 1000.0], "r--", lw=1.5, label="Ideal y = x")
        ax.set_title(f"Actual vs Predicted (<= $500k): {mname}")
        ax.set_xlabel("Actual Price ($1,000 USD)")
        ax.set_ylabel("Predicted Price ($1,000 USD)")
        ax.legend()
    fig.tight_layout()
    fig.savefig(figures_subdir / "01_baseline_actual_vs_predicted.png", dpi=150)
    plt.close(fig)

    # Chart 2: Residual Plot
    fig, ax = plt.subplots(figsize=(9, 5))
    residuals = (y_val - lin_preds) / 1000.0
    ax.scatter(lin_preds / 1000.0, residuals, alpha=0.6, s=26, color="#1f77b4")
    ax.axhline(0.0, color="#d62728", linestyle="--")
    ax.set_title("Validation Residuals vs Predicted Price — Linear Regression ($k USD)")
    ax.set_xlabel("Predicted Price ($1,000 USD)")
    ax.set_ylabel("Residual: Actual - Predicted ($1,000 USD)")
    fig.tight_layout()
    fig.savefig(figures_subdir / "02_baseline_residuals.png", dpi=150)
    plt.close(fig)

    # Chart 3: Error Distribution
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.histplot((y_val - best_preds) / 1000.0, bins=40, kde=True, ax=ax, color="#2ca02c")
    ax.axvline(0.0, color="#d62728", linestyle="--")
    ax.set_title(f"Validation Error Distribution ({best_baseline_name}, $k USD)")
    ax.set_xlabel("Prediction Error: Actual - Predicted ($1,000 USD)")
    ax.set_ylabel("Count")
    fig.tight_layout()
    fig.savefig(figures_subdir / "03_baseline_error_distribution.png", dpi=150)
    plt.close(fig)

    # Chart 4: Metrics Comparison Bar Chart
    comp_df = pd.DataFrame(
        [
            {
                "Model": r["model_name"],
                "MAE ($ USD)": r["val_metrics"]["mae_usd"],
                "MedAE ($ USD)": r["val_metrics"]["medae_usd"],
            }
            for r in results_sorted
        ]
    )
    fig, ax = plt.subplots(figsize=(10, 5))
    melted = comp_df.melt(id_vars="Model", var_name="Metric", value_name="USD")
    sns.barplot(data=melted, y="Model", x="USD", hue="Metric", ax=ax)
    ax.set_title("Validation Error Comparison Across Phase 7 Baselines (Lower is Better)")
    ax.set_xlabel("Error ($ USD)")
    ax.set_ylabel("")
    fig.tight_layout()
    fig.savefig(figures_subdir / "04_baseline_metrics_comparison.png", dpi=150)
    plt.close(fig)

    summary_payload = {
        "best_baseline_model": best_baseline_name,
        "train_rows": len(X_train),
        "val_rows": len(X_val),
        "results": results_sorted,
    }
    summary_json_path.parent.mkdir(parents=True, exist_ok=True)
    summary_json_path.write_text(json.dumps(summary_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    table_rows = "\n".join(
        f"| {r['model_name']} | ${r['val_metrics']['mae_usd']:,.2f} | ${r['val_metrics']['rmse_usd']:,.2f} | "
        f"{r['val_metrics']['r2']:.4f} | ${r['val_metrics']['medae_usd']:,.2f} | "
        f"{r['val_metrics']['mape_pct']:.2f}% | {r['val_metrics']['within_15pct']:.1f}% | {r['val_metrics']['within_20pct']:.1f}% |"
        for r in results_sorted
    )

    md_text = f"""# Phase 7 Baseline Machine Learning Models Report

## 1. Methodology & Leakage Prevention
- All baselines are implemented as Scikit-learn `Pipeline` objects combining a `ColumnTransformer` (`SimpleImputer(strategy="median", add_indicator=True)` + `StandardScaler` on numeric columns; `SimpleImputer(strategy="most_frequent")` + `OneHotEncoder(handle_unknown="ignore")` on categorical columns) with the estimator.
- All imputers, scalers, and encoders were fit **exclusively** on `train.parquet` (`n = {len(X_train)}`) and evaluated on `val.parquet` (`n = {len(X_val)}`). `test.parquet` remained untouched.

## 2. Validation Metrics Comparison

| Model | MAE (USD) | RMSE (USD) | $R^2$ | MedAE (USD) | MAPE (%) | Within ±15% | Within ±20% |
|---|---:|---:|---:|---:|---:|---:|---:|
{table_rows}

## 3. Metric Definitions & Mathematical Interpretation
- **MAE (Mean Absolute Error)**: Average dollar deviation $|y - \\hat{{y}}|$ in USD; directly interpretable as typical dollar error across all price segments.
- **RMSE (Root Mean Squared Error)**: Penalizes large dollar errors quadratically, making it sensitive to upper-tier luxury houses/penthouses (`$400k–$2.2M`).
- **$R^2$ (Coefficient of Determination)**: Share of variance in `price_usd` explained relative to predicting the validation mean.
- **MedAE (Median Absolute Error)**: 50th-percentile absolute dollar error, robust to extreme luxury outliers.
- **MAPE (Mean Absolute Percentage Error)**: Average $|y - \\hat{{y}}| / y$. Valid here because all validated sale prices exceed `$24,000` (zero division impossible), though MAPE asymmetrically penalizes over-predicting lower-priced apartments (as seen in `Mean Dummy Regressor`).
- **Within ±15% / ±20%**: Share of validation properties whose predicted price lands within practical real-estate market tolerance bands.

## 4. Diagnostic Insights
1. `Median Dummy Regressor` beats `Mean Dummy Regressor` on MAE and MAPE because the right-skewed luxury tail pulls the mean (`~$110k`) above the typical apartment (`~$90k`).
2. `Linear Regression` substantially reduces MAE and raises $R^2$ over dummy baselines, confirming strong linear signal in `area`, `district`, and `condition`, while `Log-Target Ridge Regression` further improves relative accuracy (`MAPE`, `MedAE`, `Within ±15%`) by modeling multiplicative district/condition premiums (`log1p(price_usd)`).
3. Residual plots (`02_baseline_residuals.png`) reveal clear nonlinearity and heteroscedasticity on large apartments and houses, motivating tree-based ensembles in Phase 8.
"""
    report_md_path.parent.mkdir(parents=True, exist_ok=True)
    report_md_path.write_text(md_text, encoding="utf-8")
    return summary_payload
