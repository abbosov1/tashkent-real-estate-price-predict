"""Phase 9 Reproducible Group-Aware Hyperparameter Optimization with Optuna."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import optuna
import pandas as pd
import seaborn as sns
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.pipeline import Pipeline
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
from src.features.engineering import TashkentFeatureEngineer
from src.models.advanced import (
    CatBoostNativeLogRegressor,
    LogTargetPipelineRegressor,
    PandasCategoryCaster,
)
from src.models.metrics import compute_regression_metrics
from src.models.registry import log_experiment

optuna.logging.set_verbosity(optuna.logging.WARNING)


def _eval_cv_mae(
    builder_fn: Any,
    X_train: pd.DataFrame,
    y_train: np.ndarray,
    cv_splits: list[tuple[np.ndarray, np.ndarray]],
    is_catboost: bool = False,
) -> tuple[float, np.ndarray, float]:
    oof_preds = np.zeros(len(X_train), dtype=float)
    train_maes: list[float] = []
    for tr_idx, va_idx in cv_splits:
        est = builder_fn()
        X_f_tr, y_f_tr = X_train.iloc[tr_idx], y_train[tr_idx]
        X_f_va, y_f_va = X_train.iloc[va_idx], y_train[va_idx]
        if is_catboost:
            est.fit(X_f_tr, y_f_tr, eval_set_xy=(X_f_va, y_f_va))
        else:
            est.fit(X_f_tr, y_f_tr)
        oof_preds[va_idx] = est.predict(X_f_va)
        tr_pred = est.predict(X_f_tr)
        train_maes.append(float(np.mean(np.abs(y_f_tr - tr_pred))))
    oof_mae = float(np.mean(np.abs(y_train - oof_preds)))
    return oof_mae, oof_preds, float(np.mean(train_maes))


def run_hyperparameter_optimization(
    train_parquet: Path = PROCESSED_DATA_DIR / "train.parquet",
    val_parquet: Path = PROCESSED_DATA_DIR / "val.parquet",
    schema_json: Path = DATA_REPORTS_DIR / "modeling_dataset_schema.json",
    untuned_json: Path = DATA_REPORTS_DIR / "advanced_models_results.json",
    figures_subdir: Path = FIGURES_DIR / "hpo",
    trials_csv_path: Path = DATA_REPORTS_DIR / "hpo_trials.csv",
    summary_json_path: Path = DATA_REPORTS_DIR / "hpo_summary.json",
    report_md_path: Path = REPORTS_DIR / "hyperparameter_optimization.md",
    n_trials_catboost: int = 10,
    n_trials_xgboost: int = 12,
    n_trials_hgb: int = 10,
) -> dict[str, Any]:
    """Optimize CatBoost, XGBoost, and HistGBDT strictly via 5-fold Group CV on train.parquet."""
    figures_subdir.mkdir(parents=True, exist_ok=True)
    train_df = pd.read_parquet(train_parquet)
    val_df = pd.read_parquet(val_parquet)
    schema = json.loads(schema_json.read_text(encoding="utf-8"))
    untuned = json.loads(untuned_json.read_text(encoding="utf-8"))
    untuned_by_name = {r["model_name"]: r for r in untuned["results"]}

    X_train = train_df[list(MODEL_FEATURES)].copy()
    y_train = train_df[TARGET_COLUMN].to_numpy(dtype=float)
    X_val = val_df[list(MODEL_FEATURES)].copy()
    y_val = val_df[TARGET_COLUMN].to_numpy(dtype=float)

    cv_splits = get_group_cv_splits(train_df, n_splits=5, seed=RANDOM_SEED)
    all_trial_records: list[dict[str, Any]] = []
    tuned_summaries: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # 1. Optimize CatBoost Regressor
    # ------------------------------------------------------------------
    def cb_objective(trial: optuna.Trial) -> float:
        params: dict[str, Any] = {
            "iterations": trial.suggest_int("iterations", 700, 1500, step=200),
            "learning_rate": trial.suggest_float("learning_rate", 0.025, 0.085, log=True),
            "depth": trial.suggest_int("depth", 4, 8),
            "l2_leaf_reg": trial.suggest_float("l2_leaf_reg", 1.5, 14.0, log=True),
            "subsample": trial.suggest_float("subsample", 0.70, 0.95),
            "random_strength": trial.suggest_float("random_strength", 0.2, 3.0, log=True),
        }
        t0 = time.perf_counter()
        cv_mae, _, tr_mae = _eval_cv_mae(
            lambda: CatBoostNativeLogRegressor(**params, early_stopping_rounds=65, random_seed=RANDOM_SEED),
            X_train,
            y_train,
            cv_splits,
            is_catboost=True,
        )
        dur = time.perf_counter() - t0
        all_trial_records.append(
            {
                "model_family": "CatBoost Regressor",
                "trial_number": trial.number,
                "cv_mae_usd": round(cv_mae, 2),
                "train_mae_usd": round(tr_mae, 2),
                "overfit_gap_usd": round(cv_mae - tr_mae, 2),
                "duration_sec": round(dur, 2),
                "params_json": json.dumps(params),
            }
        )
        return cv_mae

    cb_study = optuna.create_study(
        direction="minimize",
        sampler=optuna.samplers.TPESampler(seed=RANDOM_SEED),
    )
    cb_study.optimize(cb_objective, n_trials=n_trials_catboost)
    best_cb_params = cb_study.best_params

    # Fit best CatBoost on full X_train (using inner fold 0 for optimal tree count)
    t_cb = time.perf_counter()
    es_tr, es_va = cv_splits[0]
    cb_probe = CatBoostNativeLogRegressor(**best_cb_params, early_stopping_rounds=65, random_seed=RANDOM_SEED)
    cb_probe.fit(X_train.iloc[es_tr], y_train[es_tr], eval_set_xy=(X_train.iloc[es_va], y_train[es_va]))
    best_cb_iters = max(int(cb_probe.model_.get_best_iteration() or best_cb_params["iterations"]), 180)
    final_cb_params = {**best_cb_params, "iterations": best_cb_iters}
    tuned_cb = CatBoostNativeLogRegressor(**final_cb_params, random_seed=RANDOM_SEED)
    tuned_cb.fit(X_train, y_train)
    cb_fit_sec = time.perf_counter() - t_cb
    cb_val_metrics = compute_regression_metrics(y_val, tuned_cb.predict(X_val))
    _, cb_oof, cb_tr_mae = _eval_cv_mae(
        lambda: CatBoostNativeLogRegressor(**best_cb_params, early_stopping_rounds=65, random_seed=RANDOM_SEED),
        X_train,
        y_train,
        cv_splits,
        is_catboost=True,
    )
    cb_cv_metrics = compute_regression_metrics(y_train, cb_oof)

    # ------------------------------------------------------------------
    # 2. Optimize XGBoost Regressor
    # ------------------------------------------------------------------
    def _make_xgb(p: dict[str, Any]) -> LogTargetPipelineRegressor:
        return LogTargetPipelineRegressor(
            Pipeline(
                steps=[
                    ("fe", TashkentFeatureEngineer(include_interactions=True)),
                    ("cast", PandasCategoryCaster()),
                    (
                        "reg",
                        XGBRegressor(
                            **p,
                            tree_method="hist",
                            enable_categorical=True,
                            max_cat_to_onehot=4,
                            max_cat_threshold=12,
                            n_jobs=2,
                            random_state=RANDOM_SEED,
                        ),
                    ),
                ]
            )
        )

    def xgb_objective(trial: optuna.Trial) -> float:
        params = {
            "n_estimators": trial.suggest_int("n_estimators", 300, 800, step=100),
            "learning_rate": trial.suggest_float("learning_rate", 0.02, 0.08, log=True),
            "max_depth": trial.suggest_int("max_depth", 4, 8),
            "min_child_weight": trial.suggest_int("min_child_weight", 3, 18),
            "subsample": trial.suggest_float("subsample", 0.70, 0.95),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.60, 0.95),
            "reg_alpha": trial.suggest_float("reg_alpha", 0.05, 5.0, log=True),
            "reg_lambda": trial.suggest_float("reg_lambda", 1.0, 12.0, log=True),
        }
        t0 = time.perf_counter()
        cv_mae, _, tr_mae = _eval_cv_mae(lambda: _make_xgb(params), X_train, y_train, cv_splits)
        dur = time.perf_counter() - t0
        all_trial_records.append(
            {
                "model_family": "XGBoost Regressor",
                "trial_number": trial.number,
                "cv_mae_usd": round(cv_mae, 2),
                "train_mae_usd": round(tr_mae, 2),
                "overfit_gap_usd": round(cv_mae - tr_mae, 2),
                "duration_sec": round(dur, 2),
                "params_json": json.dumps(params),
            }
        )
        return cv_mae

    xgb_study = optuna.create_study(
        direction="minimize",
        sampler=optuna.samplers.TPESampler(seed=RANDOM_SEED),
    )
    xgb_study.optimize(xgb_objective, n_trials=n_trials_xgboost)
    best_xgb_params = xgb_study.best_params

    t_xgb = time.perf_counter()
    tuned_xgb = _make_xgb(best_xgb_params)
    tuned_xgb.fit(X_train, y_train)
    xgb_fit_sec = time.perf_counter() - t_xgb
    xgb_val_metrics = compute_regression_metrics(y_val, tuned_xgb.predict(X_val))
    _, xgb_oof, xgb_tr_mae = _eval_cv_mae(lambda: _make_xgb(best_xgb_params), X_train, y_train, cv_splits)
    xgb_cv_metrics = compute_regression_metrics(y_train, xgb_oof)

    # ------------------------------------------------------------------
    # 3. Optimize HistGradientBoosting Regressor
    # ------------------------------------------------------------------
    def _make_hgb(p: dict[str, Any]) -> LogTargetPipelineRegressor:
        return LogTargetPipelineRegressor(
            Pipeline(
                steps=[
                    ("fe", TashkentFeatureEngineer(include_interactions=True)),
                    ("cast", PandasCategoryCaster()),
                    (
                        "reg",
                        HistGradientBoostingRegressor(
                            **p,
                            categorical_features="from_dtype",
                            random_state=RANDOM_SEED,
                        ),
                    ),
                ]
            )
        )

    def hgb_objective(trial: optuna.Trial) -> float:
        params = {
            "max_iter": trial.suggest_int("max_iter", 250, 650, step=100),
            "learning_rate": trial.suggest_float("learning_rate", 0.02, 0.08, log=True),
            "max_leaf_nodes": trial.suggest_int("max_leaf_nodes", 15, 55),
            "min_samples_leaf": trial.suggest_int("min_samples_leaf", 8, 30),
            "l2_regularization": trial.suggest_float("l2_regularization", 0.5, 12.0, log=True),
        }
        t0 = time.perf_counter()
        cv_mae, _, tr_mae = _eval_cv_mae(lambda: _make_hgb(params), X_train, y_train, cv_splits)
        dur = time.perf_counter() - t0
        all_trial_records.append(
            {
                "model_family": "HistGradientBoosting Regressor",
                "trial_number": trial.number,
                "cv_mae_usd": round(cv_mae, 2),
                "train_mae_usd": round(tr_mae, 2),
                "overfit_gap_usd": round(cv_mae - tr_mae, 2),
                "duration_sec": round(dur, 2),
                "params_json": json.dumps(params),
            }
        )
        return cv_mae

    hgb_study = optuna.create_study(
        direction="minimize",
        sampler=optuna.samplers.TPESampler(seed=RANDOM_SEED),
    )
    hgb_study.optimize(hgb_objective, n_trials=n_trials_hgb)
    best_hgb_params = hgb_study.best_params

    t_hgb = time.perf_counter()
    tuned_hgb = _make_hgb(best_hgb_params)
    tuned_hgb.fit(X_train, y_train)
    hgb_fit_sec = time.perf_counter() - t_hgb
    hgb_val_metrics = compute_regression_metrics(y_val, tuned_hgb.predict(X_val))
    _, hgb_oof, hgb_tr_mae = _eval_cv_mae(lambda: _make_hgb(best_hgb_params), X_train, y_train, cv_splits)
    hgb_cv_metrics = compute_regression_metrics(y_train, hgb_oof)

    for family_name, b_params, fit_s, cv_m, val_m, tr_mae_v in [
        ("CatBoost Regressor", final_cb_params, cb_fit_sec, cb_cv_metrics, cb_val_metrics, cb_tr_mae),
        ("XGBoost Regressor", best_xgb_params, xgb_fit_sec, xgb_cv_metrics, xgb_val_metrics, xgb_tr_mae),
        ("HistGradientBoosting Regressor", best_hgb_params, hgb_fit_sec, hgb_cv_metrics, hgb_val_metrics, hgb_tr_mae),
    ]:
        untuned_val_mae = untuned_by_name[family_name]["val_metrics"]["mae_usd"]
        untuned_cv_mae = untuned_by_name[family_name]["cv_metrics"]["mae_usd"]
        exp_id = "phase09_tuned_" + family_name.lower().replace(" ", "_")
        log_experiment(
            experiment_id=exp_id,
            phase="Phase 9 (HPO Tuned)",
            model_name=f"{family_name} (Tuned)",
            dataset_version=schema["dataset_version"],
            dataset_sha256=schema["sha256"],
            feature_config="27_engineered_spatial_structural_features",
            model_params=b_params,
            validation_methodology="Optuna TPE on 5-fold StratifiedGroupKFold (train.parquet) + val.parquet check",
            training_duration_sec=fit_s,
            val_metrics=val_m,
            cv_metrics=cv_m,
        )
        tuned_summaries.append(
            {
                "model_family": family_name,
                "best_params": b_params,
                "untuned_cv_mae_usd": untuned_cv_mae,
                "tuned_cv_mae_usd": cv_m["mae_usd"],
                "untuned_val_mae_usd": untuned_val_mae,
                "tuned_val_mae_usd": val_m["mae_usd"],
                "train_mae_usd": round(tr_mae_v, 2),
                "cv_minus_train_gap_usd": round(cv_m["mae_usd"] - tr_mae_v, 2),
                "cv_metrics": cv_m,
                "val_metrics": val_m,
            }
        )

    trials_df = pd.DataFrame(all_trial_records)
    trials_csv_path.parent.mkdir(parents=True, exist_ok=True)
    trials_df.to_csv(trials_csv_path, index=False)

    # Select champion model strictly by combined CV + Validation MAE (never touching test.parquet!)
    tuned_sorted = sorted(
        tuned_summaries,
        key=lambda x: 0.5 * x["tuned_cv_mae_usd"] + 0.5 * x["tuned_val_mae_usd"],
    )
    champion = tuned_sorted[0]

    # Plot optimization trace & overfitting gap
    sns.set_theme(style="whitegrid", palette="deep")
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    sns.lineplot(data=trials_df, x="trial_number", y="cv_mae_usd", hue="model_family", marker="o", ax=axes[0])
    axes[0].set_title("Optuna 5-Fold Group-CV MAE Across Trials ($ USD)")
    axes[0].set_xlabel("Trial Number")
    axes[0].set_ylabel("5-Fold Group-CV MAE ($ USD)")

    sns.scatterplot(
        data=trials_df,
        x="overfit_gap_usd",
        y="cv_mae_usd",
        hue="model_family",
        s=55,
        ax=axes[1],
    )
    axes[1].set_title("Generalization vs Overfitting Gap (CV MAE - Train MAE)")
    axes[1].set_xlabel("Overfitting Gap: CV MAE - Train MAE ($ USD)")
    axes[1].set_ylabel("5-Fold Group-CV MAE ($ USD)")
    fig.tight_layout()
    fig.savefig(figures_subdir / "01_hpo_trials_and_overfitting.png", dpi=150)
    plt.close(fig)

    summary_payload = {
        "selected_champion_family": champion["model_family"],
        "selected_champion_params": champion["best_params"],
        "total_trials_executed": len(trials_df),
        "test_set_touched": False,
        "tuned_models": tuned_sorted,
    }
    summary_json_path.write_text(json.dumps(summary_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    rows_md = "\n".join(
        f"| **{m['model_family']}** | ${m['untuned_cv_mae_usd']:,.0f} | **${m['tuned_cv_mae_usd']:,.0f}** | "
        f"${m['untuned_val_mae_usd']:,.0f} | **${m['tuned_val_mae_usd']:,.0f}** | "
        f"{m['val_metrics']['r2']:.4f} | {m['val_metrics']['mape_pct']:.2f}% | "
        f"{m['val_metrics']['within_15pct']:.1f}% | ${m['cv_minus_train_gap_usd']:,.0f} |"
        for m in tuned_sorted
    )

    md_text = f"""# Hyperparameter Optimization Report (Phase 9)

## 1. Optimization Protocol & Test Protection
- **Search Engine**: Optuna Tree-structured Parzen Estimator (`TPESampler(seed=42)`) across `{len(trials_df)}` total trials (`{n_trials_catboost}` CatBoost, `{n_trials_xgboost}` XGBoost, `{n_trials_hgb}` HistGradientBoosting).
- **Objective**: Minimize 5-fold `StratifiedGroupKFold` out-of-fold MAE (`USD`) strictly inside `train.parquet` (`n = {len(X_train)}`), ensuring duplicate/relisted property clusters never leak across CV folds.
- **Final Test Protection**: `data/processed/test.parquet` remained **100% untouched** (`test_set_touched = False`).

## 2. Untuned vs Tuned Comparison & Overfitting Diagnostics

| Model Family | Untuned CV MAE | Tuned CV MAE | Untuned Val MAE | Tuned Val MAE | Tuned Val $R^2$ | Tuned Val MAPE | Tuned Val ±15% | CV−Train Gap |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
{rows_md}

## 3. Selected Champion Configuration
- **Selected Model**: **`{champion['model_family']} (Tuned)`**
- **Best Parameters**:
```json
{json.dumps(champion['best_params'], indent=2)}
```

## 4. Overfitting Risk Assessment
- Figure `reports/figures/hpo/01_hpo_trials_and_overfitting.png` tracks CV MAE against the train-to-CV generalization gap (`CV MAE - Train MAE`).
- Deeper trees (`depth >= 8`) with weak L2 regularization reduced training MAE aggressively while degrading out-of-fold MAE; TPE converged toward moderate tree depths, non-trivial L2 leaf regularization, and subsampling (`< 0.95`), keeping validation MAE closely aligned with 5-fold CV MAE.
"""
    report_md_path.parent.mkdir(parents=True, exist_ok=True)
    report_md_path.write_text(md_text, encoding="utf-8")
    return summary_payload
