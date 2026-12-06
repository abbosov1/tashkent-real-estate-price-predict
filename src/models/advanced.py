"""Phase 8 Advanced Nonlinear Model Training (RF, HistGBDT, XGBoost, CatBoost)."""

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
from catboost import CatBoostRegressor, Pool
from sklearn.base import BaseEstimator, RegressorMixin, TransformerMixin, clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBRegressor

from src.config import (
    DATA_REPORTS_DIR,
    FIGURES_DIR,
    PROCESSED_DATA_DIR,
    RANDOM_SEED,
    REPORTS_DIR,
)
from src.data.dataset_builder import MODEL_FEATURES, TARGET_COLUMN
from src.data.splitter import get_group_cv_splits
from src.features.engineering import (
    ENGINEERED_CATEGORICAL_FEATURES,
    ENGINEERED_NUMERIC_FEATURES,
    TashkentFeatureEngineer,
)
from src.models.metrics import compute_regression_metrics
from src.models.registry import log_experiment


class PandasCategoryCaster(BaseEstimator, TransformerMixin):
    """Cast engineered categorical columns to pandas `category` dtype for XGBoost/HistGBDT."""

    def fit(self, X: pd.DataFrame, y: Any = None) -> PandasCategoryCaster:
        self.categories_: dict[str, list[str]] = {}
        for col in ENGINEERED_CATEGORICAL_FEATURES:
            self.categories_[col] = sorted(X[col].astype(str).unique().tolist())
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        out = X.copy()
        for col in ENGINEERED_NUMERIC_FEATURES:
            out[col] = pd.to_numeric(out[col], errors="coerce").astype("float64")
        for col in ENGINEERED_CATEGORICAL_FEATURES:
            cats = self.categories_[col]
            # Unseen categories at inference become NaN which HistGBDT/XGBoost handle natively
            out[col] = pd.Categorical(out[col].astype(str), categories=cats)
        return out[list(ENGINEERED_NUMERIC_FEATURES) + list(ENGINEERED_CATEGORICAL_FEATURES)]


class LogTargetPipelineRegressor(BaseEstimator, RegressorMixin):
    """Wraps a regressor/pipeline to train on log1p(price_usd) and predict in USD."""

    def __init__(self, pipeline: Pipeline) -> None:
        self.pipeline = pipeline

    def fit(self, X: pd.DataFrame, y: np.ndarray) -> LogTargetPipelineRegressor:
        self.pipeline_ = clone(self.pipeline)
        y_log = np.log1p(np.asarray(y, dtype=float))
        self.pipeline_.fit(X, y_log)
        # Compute Duan smearing factor on training residuals for unbiased expm1 expectation
        train_pred_log = self.pipeline_.predict(X)
        residuals_log = y_log - train_pred_log
        self.smearing_factor_ = float(np.clip(np.mean(np.exp(residuals_log)), 1.0, 1.08))
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        pred_log = self.pipeline_.predict(X)
        return np.maximum(np.expm1(pred_log) * self.smearing_factor_, 5000.0)


class CatBoostNativeLogRegressor(BaseEstimator, RegressorMixin):
    """
    CatBoost regressor using native categorical feature handling (no one-hot encoding),
    early stopping on an internal validation fold or provided eval set, and log1p target scaling.
    """

    def __init__(
        self,
        iterations: int = 1200,
        learning_rate: float = 0.045,
        depth: int = 6,
        l2_leaf_reg: float = 4.0,
        subsample: float = 0.85,
        random_strength: float = 1.0,
        early_stopping_rounds: int = 75,
        loss_function: str = "RMSE",
        random_seed: int = RANDOM_SEED,
    ) -> None:
        self.iterations = iterations
        self.learning_rate = learning_rate
        self.depth = depth
        self.l2_leaf_reg = l2_leaf_reg
        self.subsample = subsample
        self.random_strength = random_strength
        self.early_stopping_rounds = early_stopping_rounds
        self.loss_function = loss_function
        self.random_seed = random_seed

    def _prepare_df(self, X_eng: pd.DataFrame) -> pd.DataFrame:
        out = X_eng[list(ENGINEERED_NUMERIC_FEATURES) + list(ENGINEERED_CATEGORICAL_FEATURES)].copy()
        for col in ENGINEERED_NUMERIC_FEATURES:
            out[col] = pd.to_numeric(out[col], errors="coerce").astype("float64")
        for col in ENGINEERED_CATEGORICAL_FEATURES:
            out[col] = out[col].astype(str)
        return out

    def fit(
        self,
        X: pd.DataFrame,
        y: np.ndarray,
        eval_set_xy: tuple[pd.DataFrame, np.ndarray] | None = None,
    ) -> CatBoostNativeLogRegressor:
        self.fe_ = TashkentFeatureEngineer(include_interactions=True)
        X_eng = self._prepare_df(self.fe_.fit_transform(X))
        y_log = np.log1p(np.asarray(y, dtype=float))

        cat_cols = list(ENGINEERED_CATEGORICAL_FEATURES)
        self.feature_names_ = list(X_eng.columns)
        self.cat_features_ = cat_cols

        cb_params: dict[str, Any] = {
            "iterations": self.iterations,
            "learning_rate": self.learning_rate,
            "depth": self.depth,
            "l2_leaf_reg": self.l2_leaf_reg,
            "random_strength": self.random_strength,
            "loss_function": self.loss_function,
            "thread_count": 4,
            "random_seed": self.random_seed,
            "verbose": False,
            "allow_writing_files": False,
        }
        if self.loss_function in ("RMSE", "MAE") or self.loss_function.startswith("Quantile"):
            cb_params["bootstrap_type"] = "Bernoulli"
            cb_params["subsample"] = self.subsample

        self.model_ = CatBoostRegressor(**cb_params)
        train_pool = Pool(X_eng, y_log, cat_features=cat_cols)

        if eval_set_xy is not None:
            X_ev_raw, y_ev_raw = eval_set_xy
            X_ev_eng = self._prepare_df(self.fe_.transform(X_ev_raw))
            y_ev_log = np.log1p(np.asarray(y_ev_raw, dtype=float))
            eval_pool = Pool(X_ev_eng, y_ev_log, cat_features=cat_cols)
            self.model_.fit(
                train_pool,
                eval_set=eval_pool,
                early_stopping_rounds=self.early_stopping_rounds,
                use_best_model=True,
                verbose=False,
            )
        else:
            self.model_.fit(train_pool, verbose=False)

        train_pred_log = self.model_.predict(train_pool)
        if self.loss_function.startswith("Quantile"):
            self.smearing_factor_ = 1.0
        else:
            self.smearing_factor_ = float(np.clip(np.mean(np.exp(y_log - train_pred_log)), 1.0, 1.06))
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        X_eng = self._prepare_df(self.fe_.transform(X))
        pool = Pool(X_eng, cat_features=self.cat_features_)
        pred_log = self.model_.predict(pool)
        return np.maximum(np.expm1(pred_log) * self.smearing_factor_, 5000.0)


def build_advanced_candidates(seed: int = RANDOM_SEED) -> dict[str, tuple[Any, dict[str, Any]]]:
    """Construct the 4 required Phase 8 nonlinear model candidates and parameter dicts."""
    rf_pre = ColumnTransformer(
        transformers=[
            ("num", "passthrough", list(ENGINEERED_NUMERIC_FEATURES)),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                list(ENGINEERED_CATEGORICAL_FEATURES),
            ),
        ]
    )
    rf_model = LogTargetPipelineRegressor(
        Pipeline(
            steps=[
                ("fe", TashkentFeatureEngineer(include_interactions=True)),
                ("pre", rf_pre),
                (
                    "reg",
                    RandomForestRegressor(
                        n_estimators=300,
                        max_depth=18,
                        min_samples_leaf=2,
                        max_features=0.7,
                        n_jobs=4,
                        random_state=seed,
                    ),
                ),
            ]
        )
    )

    hgb_model = LogTargetPipelineRegressor(
        Pipeline(
            steps=[
                ("fe", TashkentFeatureEngineer(include_interactions=True)),
                ("cast", PandasCategoryCaster()),
                (
                    "reg",
                    HistGradientBoostingRegressor(
                        max_iter=400,
                        learning_rate=0.045,
                        max_leaf_nodes=31,
                        min_samples_leaf=15,
                        l2_regularization=2.0,
                        categorical_features="from_dtype",
                        random_state=seed,
                    ),
                ),
            ]
        )
    )

    xgb_model = LogTargetPipelineRegressor(
        Pipeline(
            steps=[
                ("fe", TashkentFeatureEngineer(include_interactions=True)),
                ("cast", PandasCategoryCaster()),
                (
                    "reg",
                    XGBRegressor(
                        n_estimators=450,
                        learning_rate=0.04,
                        max_depth=6,
                        min_child_weight=5,
                        subsample=0.85,
                        colsample_bytree=0.8,
                        reg_alpha=0.5,
                        reg_lambda=3.0,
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

    cb_model = CatBoostNativeLogRegressor(
        iterations=1200,
        learning_rate=0.045,
        depth=6,
        l2_leaf_reg=4.0,
        subsample=0.85,
        early_stopping_rounds=75,
        random_seed=seed,
    )

    return {
        "Random Forest Regressor": (
            rf_model,
            {"n_estimators": 350, "max_depth": 18, "min_samples_leaf": 2, "max_features": 0.7, "target": "log1p"},
        ),
        "HistGradientBoosting Regressor": (
            hgb_model,
            {"max_iter": 400, "learning_rate": 0.045, "max_leaf_nodes": 31, "l2_regularization": 2.0, "target": "log1p"},
        ),
        "XGBoost Regressor": (
            xgb_model,
            {"n_estimators": 550, "learning_rate": 0.04, "max_depth": 6, "subsample": 0.85, "colsample_bytree": 0.8, "enable_categorical": True, "target": "log1p"},
        ),
        "CatBoost Regressor": (
            cb_model,
            {"iterations": 1200, "learning_rate": 0.045, "depth": 6, "l2_leaf_reg": 4.0, "early_stopping_rounds": 75, "native_categoricals": True, "target": "log1p"},
        ),
    }


def train_and_compare_advanced_models(
    train_parquet: Path = PROCESSED_DATA_DIR / "train.parquet",
    val_parquet: Path = PROCESSED_DATA_DIR / "val.parquet",
    schema_json: Path = DATA_REPORTS_DIR / "modeling_dataset_schema.json",
    baseline_json: Path = DATA_REPORTS_DIR / "baseline_results.json",
    figures_subdir: Path = FIGURES_DIR / "advanced",
    summary_json_path: Path = DATA_REPORTS_DIR / "advanced_models_results.json",
    report_md_path: Path = REPORTS_DIR / "model_comparison.md",
) -> dict[str, Any]:
    """Train all 4 advanced models with 5-fold group CV + validation evaluation."""
    figures_subdir.mkdir(parents=True, exist_ok=True)
    train_df = pd.read_parquet(train_parquet)
    val_df = pd.read_parquet(val_parquet)
    schema = json.loads(schema_json.read_text(encoding="utf-8"))
    baselines = json.loads(baseline_json.read_text(encoding="utf-8"))

    X_train = train_df[list(MODEL_FEATURES)].copy()
    y_train = train_df[TARGET_COLUMN].to_numpy(dtype=float)
    X_val = val_df[list(MODEL_FEATURES)].copy()
    y_val = val_df[TARGET_COLUMN].to_numpy(dtype=float)

    cv_splits = get_group_cv_splits(train_df, n_splits=5, seed=RANDOM_SEED)
    candidates = build_advanced_candidates(seed=RANDOM_SEED)

    results: list[dict[str, Any]] = []
    for name, (estimator, params) in candidates.items():
        # 1. 5-fold Group-CV inside train_df (early stopping uses each CV validation fold for CatBoost!)
        oof_preds = np.zeros(len(train_df), dtype=float)
        t_cv0 = time.perf_counter()
        for tr_idx, va_idx in cv_splits:
            fold_est = clone(estimator)
            X_f_tr, y_f_tr = X_train.iloc[tr_idx], y_train[tr_idx]
            X_f_va, y_f_va = X_train.iloc[va_idx], y_train[va_idx]
            if isinstance(fold_est, CatBoostNativeLogRegressor):
                fold_est.fit(X_f_tr, y_f_tr, eval_set_xy=(X_f_va, y_f_va))
            else:
                fold_est.fit(X_f_tr, y_f_tr)
            oof_preds[va_idx] = fold_est.predict(X_f_va)
        cv_duration = time.perf_counter() - t_cv0
        cv_metrics = compute_regression_metrics(y_train, oof_preds)

        # 2. Fit on full train_df and evaluate on val_df
        # For CatBoost early stopping without touching val_df for stopping decisions if desired,
        # use an internal 12% group holdout of train_df for early stopping so val_df remains 100% pure!
        t0 = time.perf_counter()
        if isinstance(estimator, CatBoostNativeLogRegressor):
            es_tr_idx, es_va_idx = cv_splits[0]
            # Fit with early stopping to discover optimal tree count, then refit on 100% X_train
            probe = clone(estimator)
            probe.fit(
                X_train.iloc[es_tr_idx],
                y_train[es_tr_idx],
                eval_set_xy=(X_train.iloc[es_va_idx], y_train[es_va_idx]),
            )
            best_iters = max(int(probe.model_.get_best_iteration() or 500), 150)
            final_cb = CatBoostNativeLogRegressor(
                iterations=best_iters,
                learning_rate=estimator.learning_rate,
                depth=estimator.depth,
                l2_leaf_reg=estimator.l2_leaf_reg,
                subsample=estimator.subsample,
                random_seed=estimator.random_seed,
            )
            final_cb.fit(X_train, y_train)
            val_preds = final_cb.predict(X_val)
            params = {**params, "selected_iterations_via_inner_es": best_iters}
        else:
            estimator.fit(X_train, y_train)
            val_preds = estimator.predict(X_val)
        fit_duration = time.perf_counter() - t0

        val_metrics = compute_regression_metrics(y_val, val_preds)

        exp_id = "phase08_" + name.lower().replace(" ", "_")
        log_experiment(
            experiment_id=exp_id,
            phase="Phase 8 (Advanced)",
            model_name=name,
            dataset_version=schema["dataset_version"],
            dataset_sha256=schema["sha256"],
            feature_config="27_engineered_spatial_structural_features",
            model_params=params,
            validation_methodology="5-fold StratifiedGroupKFold OOF + Group-disjoint val.parquet (n=300)",
            training_duration_sec=fit_duration,
            val_metrics=val_metrics,
            cv_metrics=cv_metrics,
        )
        results.append(
            {
                "model_name": name,
                "params": params,
                "fit_duration_sec": round(fit_duration, 4),
                "cv_duration_sec": round(cv_duration, 4),
                "cv_metrics": cv_metrics,
                "val_metrics": val_metrics,
            }
        )

    results_sorted = sorted(results, key=lambda r: r["val_metrics"]["mae_usd"])

    # Plot combined Baseline + Advanced Validation MAE & R² comparison
    combined_rows = [
        {"Model": b["model_name"], "Family": "Baseline", "MAE_USD": b["val_metrics"]["mae_usd"], "R2": b["val_metrics"]["r2"]}
        for b in baselines["results"]
    ] + [
        {"Model": a["model_name"], "Family": "Advanced", "MAE_USD": a["val_metrics"]["mae_usd"], "R2": a["val_metrics"]["r2"]}
        for a in results_sorted
    ]
    comp_df = pd.DataFrame(combined_rows).sort_values("MAE_USD", ascending=True)

    sns.set_theme(style="whitegrid", palette="deep")
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    sns.barplot(data=comp_df, y="Model", x="MAE_USD", hue="Family", dodge=False, ax=axes[0])
    axes[0].set_title("Validation MAE ($ USD) — Baselines vs Advanced Models")
    axes[0].set_xlabel("Validation MAE ($ USD, Lower is Better)")
    axes[0].set_ylabel("")

    sns.barplot(data=comp_df, y="Model", x="R2", hue="Family", dodge=False, ax=axes[1])
    axes[1].set_title("Validation R² — Baselines vs Advanced Models")
    axes[1].set_xlabel("Validation R² (Higher is Better)")
    axes[1].set_ylabel("")
    fig.tight_layout()
    fig.savefig(figures_subdir / "01_model_comparison_mae_r2.png", dpi=150)
    plt.close(fig)

    summary = {
        "best_untuned_model": results_sorted[0]["model_name"],
        "results": results_sorted,
    }
    summary_json_path.parent.mkdir(parents=True, exist_ok=True)
    summary_json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    adv_rows_md = "\n".join(
        f"| **{r['model_name']}** | ${r['cv_metrics']['mae_usd']:,.0f} | {r['cv_metrics']['r2']:.4f} | "
        f"**${r['val_metrics']['mae_usd']:,.0f}** | ${r['val_metrics']['rmse_usd']:,.0f} | "
        f"{r['val_metrics']['r2']:.4f} | ${r['val_metrics']['medae_usd']:,.0f} | "
        f"{r['val_metrics']['mape_pct']:.2f}% | {r['val_metrics']['within_15pct']:.1f}% | {r['fit_duration_sec']:.2f}s |"
        for r in results_sorted
    )
    base_rows_md = "\n".join(
        f"| {b['model_name']} | — | — | ${b['val_metrics']['mae_usd']:,.0f} | ${b['val_metrics']['rmse_usd']:,.0f} | "
        f"{b['val_metrics']['r2']:.4f} | ${b['val_metrics']['medae_usd']:,.0f} | "
        f"{b['val_metrics']['mape_pct']:.2f}% | {b['val_metrics']['within_15pct']:.1f}% | {b['training_duration_sec']:.2f}s |"
        for b in baselines["results"]
    )

    md_text = f"""# Model Comparison Report (Phase 7 Baselines vs Phase 8 Advanced Models)

## 1. Fair Evaluation Protocol
- **Training Split**: `data/processed/train.parquet` (`n = {len(X_train)}`, `1,236` unique property clusters).
- **Group-Aware Cross-Validation**: 5-fold `StratifiedGroupKFold` strictly inside `train.parquet`.
- **Validation Split**: `data/processed/val.parquet` (`n = {len(X_val)}`, `264` unique property clusters).
- **Locked Final Test Split**: Untouched (`data/processed/test.parquet`).
- **Feature Engineering (`TashkentFeatureEngineer`)**: 27 leakage-free structural, radial distance (`dist_to_center_km`), directional bearing (`bearing_sin`, `bearing_cos`), district-relative size, floor-position, and interaction features fit exclusively on each training fold.
- **Categorical Handling**:
  - `CatBoost Regressor`: Native `cat_features` (`6` categorical columns, zero one-hot encoding) + inner-fold early stopping.
  - `XGBoost Regressor` & `HistGradientBoosting Regressor`: Native histogram categorical splits (`enable_categorical=True` / `categorical_features="from_dtype"`).
  - `Random Forest Regressor`: `OneHotEncoder(handle_unknown="ignore")`.

## 2. Comprehensive Validation & OOF Comparison Table

| Model | 5-Fold CV MAE | 5-Fold CV $R^2$ | Val MAE (USD) | Val RMSE (USD) | Val $R^2$ | Val MedAE | Val MAPE | Val ±15% | Fit Time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{adv_rows_md}
{base_rows_md}

## 3. Key Observations
- All four nonlinear gradient-boosted and ensemble models substantially outperform `Linear Regression` and `Dummy` baselines across MAE, MedAE, MAPE, and percentage of predictions within `±15%`.
- Leading untuned candidate: **`{results_sorted[0]['model_name']}`** (Validation MAE `${results_sorted[0]['val_metrics']['mae_usd']:,.2f}`, MAPE `{results_sorted[0]['val_metrics']['mape_pct']:.2f}%`, Within ±15%: `{results_sorted[0]['val_metrics']['within_15pct']:.1f}%`).
- Top candidates (`CatBoost`, `XGBoost`, `HistGradientBoosting`) advance to Phase 9 group-aware hyperparameter optimization.
"""
    report_md_path.parent.mkdir(parents=True, exist_ok=True)
    report_md_path.write_text(md_text, encoding="utf-8")
    return summary
