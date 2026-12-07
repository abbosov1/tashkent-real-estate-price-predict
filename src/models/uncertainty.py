"""Phase 12 Locally Adaptive Split Conformal Prediction Intervals & Reliability Scoring."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.base import BaseEstimator
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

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
from src.models.advanced import PandasCategoryCaster
from src.models.evaluation import instantiate_tuned_model


class CalibratedUncertaintyPredictor(BaseEstimator):
    """
    Locally-adaptive Split Conformal Prediction in log-price space + k-NN density & completeness
    reliability scoring.
    - Residual spread estimator `sigma_hat(x)` is fit on 5-fold OOF residuals strictly inside `train_df`.
    - Finite-sample conformal quantiles (`80%` and `90%`) are calibrated on held-out `val_df`.
    - Empirical coverage and interval widths are verified on untouched `test_df`.
    """

    def __init__(self, min_scale: float = 0.06, random_seed: int = RANDOM_SEED) -> None:
        self.min_scale = min_scale
        self.random_seed = random_seed

    def fit_from_train_and_calibration(
        self,
        point_model: Any,
        train_df: pd.DataFrame,
        cal_df: pd.DataFrame,
    ) -> CalibratedUncertaintyPredictor:
        from sklearn.base import clone

        X_tr = train_df[list(MODEL_FEATURES)].copy()
        y_tr = train_df[TARGET_COLUMN].to_numpy(dtype=float)

        # 1. Compute out-of-fold log absolute residuals on train_df to fit local difficulty model
        cv_splits = get_group_cv_splits(train_df, n_splits=5, seed=self.random_seed)
        oof_abs_log_err = np.zeros(len(train_df), dtype=float)
        for tr_i, va_i in cv_splits:
            m_fold = clone(point_model)
            m_fold.fit(X_tr.iloc[tr_i], y_tr[tr_i])
            p_fold = m_fold.predict(X_tr.iloc[va_i])
            oof_abs_log_err[va_i] = np.abs(np.log(y_tr[va_i]) - np.log(np.maximum(p_fold, 1000.0)))

        self.spread_pipeline_ = Pipeline(
            steps=[
                ("fe", TashkentFeatureEngineer(include_interactions=True)),
                ("cast", PandasCategoryCaster()),
                (
                    "reg",
                    HistGradientBoostingRegressor(
                        max_iter=120,
                        learning_rate=0.05,
                        max_leaf_nodes=15,
                        min_samples_leaf=25,
                        l2_regularization=5.0,
                        categorical_features="from_dtype",
                        random_state=self.random_seed,
                    ),
                ),
            ]
        )
        self.spread_pipeline_.fit(X_tr, oof_abs_log_err)

        # 2. Calibrate finite-sample split conformal quantiles on held-out cal_df (val.parquet)
        X_cal = cal_df[list(MODEL_FEATURES)].copy()
        y_cal = cal_df[TARGET_COLUMN].to_numpy(dtype=float)
        pred_cal = np.maximum(point_model.predict(X_cal), 1000.0)
        scale_cal = np.maximum(self.spread_pipeline_.predict(X_cal), self.min_scale)
        scores_cal = np.abs(np.log(y_cal) - np.log(pred_cal)) / scale_cal

        n_cal = len(scores_cal)
        self.quantiles_: dict[str, float] = {}
        for level_name, coverage in (("80", 0.80), ("90", 0.90)):
            rank = min(math.ceil((n_cal + 1) * coverage), n_cal)
            q_val = float(np.sort(scores_cal)[rank - 1])
            self.quantiles_[level_name] = q_val

        # 3. Fit training-distribution density / support statistics for honest reliability labels
        self.district_train_counts_: dict[str, int] = {
            str(k): int(v) for k, v in train_df["district"].value_counts().items()
        }
        self.fe_density_ = TashkentFeatureEngineer(include_interactions=False)
        X_tr_eng = self.fe_density_.fit_transform(X_tr)
        dense_cols = ["log_area", "rooms", "dist_to_center_km", "floor_ratio"]
        self.dense_cols_ = dense_cols
        self.scaler_ = StandardScaler()
        Z_tr = self.scaler_.fit_transform(X_tr_eng[dense_cols].to_numpy(dtype=float))
        self.nn_ = NearestNeighbors(n_neighbors=5, metric="euclidean")
        self.nn_.fit(Z_tr)
        tr_dists, _ = self.nn_.kneighbors(Z_tr)
        # Distance to 4th neighbor (excluding self at index 0)
        mean_nb_dist = np.mean(tr_dists[:, 1:], axis=1)
        self.knn_p75_ = float(np.quantile(mean_nb_dist, 0.75))
        self.knn_p95_ = float(np.quantile(mean_nb_dist, 0.95))
        self.area_p01_ = float(train_df["area"].quantile(0.01))
        self.area_p99_ = float(train_df["area"].quantile(0.99))

        return self

    def predict_intervals(
        self,
        X: pd.DataFrame,
        point_preds_usd: np.ndarray | list[float],
    ) -> dict[str, np.ndarray]:
        """Compute calibrated 80% and 90% USD prediction intervals."""
        scales = np.maximum(self.spread_pipeline_.predict(X[list(MODEL_FEATURES)]), self.min_scale)
        p = np.maximum(np.asarray(point_preds_usd, dtype=float), 1000.0)
        out: dict[str, np.ndarray] = {}
        for level_name, q_val in self.quantiles_.items():
            hw = np.clip(q_val * scales, 0.05, 1.25)
            out[f"lower_{level_name}_usd"] = np.round(p * np.exp(-hw), 2)
            out[f"upper_{level_name}_usd"] = np.round(p * np.exp(hw), 2)
        return out

    def assess_reliability(self, single_raw_df: pd.DataFrame) -> dict[str, Any]:
        """
        Return honest reliability tier ('High', 'Moderate', 'Low') and explanation grounded in:
        - Training sample density in district
        - Input feature completeness
        - Standardized k-NN distance to similar training examples
        """
        row = single_raw_df.iloc[0]
        dist_name = str(row.get("district") or "Unknown")
        n_dist = self.district_train_counts_.get(dist_name, 0)

        missing_optional: list[str] = []
        if pd.isna(row.get("rooms")):
            missing_optional.append("rooms")
        if pd.isna(row.get("floor")):
            missing_optional.append("floor")
        if pd.isna(row.get("total_floors")):
            missing_optional.append("total_floors")
        if str(row.get("condition") or "Unknown") == "Unknown":
            missing_optional.append("condition")
        if pd.isna(row.get("latitude")) or pd.isna(row.get("longitude")):
            missing_optional.append("exact_coordinates")

        eng = self.fe_density_.transform(single_raw_df.iloc[[0]])
        z_query = self.scaler_.transform(eng[self.dense_cols_].to_numpy(dtype=float))
        dists, _ = self.nn_.kneighbors(z_query)
        avg_knn_dist = float(np.mean(dists[0]))

        area_val = float(row["area"])
        prop_type = str(row.get("property_type") or "Apartment")

        reasons: list[str] = []
        score = 100

        if n_dist < 40:
            score -= 25
            reasons.append(f"district '{dist_name}' has limited training representation ({n_dist} listings)")
        elif n_dist < 100:
            score -= 10
            reasons.append(f"district '{dist_name}' has moderate training volume ({n_dist} listings)")
        else:
            reasons.append(f"well-represented district '{dist_name}' ({n_dist} training listings)")

        if prop_type != "Apartment":
            score -= 25
            reasons.append(f"property type '{prop_type}' has higher variance due to unobserved land-lot size")

        if area_val < self.area_p01_ or area_val > self.area_p99_:
            score -= 25
            reasons.append(f"area ({area_val:.1f} m²) lies outside the central 1st–99th training percentile ({self.area_p01_:.0f}–{self.area_p99_:.0f} m²)")

        if avg_knn_dist > self.knn_p95_:
            score -= 25
            reasons.append("feature combination is far from typical training listings (extrapolation zone)")
        elif avg_knn_dist > self.knn_p75_:
            score -= 10

        if len(missing_optional) >= 2:
            score -= 15
            reasons.append(f"omitted optional inputs ({', '.join(missing_optional)}) were imputed from district defaults")
        elif len(missing_optional) == 1:
            score -= 5
            reasons.append(f"optional field '{missing_optional[0]}' used district fallback")

        if score >= 80:
            label = "High"
        elif score >= 55:
            label = "Moderate"
        else:
            label = "Low"

        summary_text = (
            f"{label} reliability ({'; '.join(reasons)}). "
            "Note: This output is a statistical market asking-price estimate, not a certified appraisal."
        )
        return {
            "reliability_level": label,
            "district_training_count": n_dist,
            "knn_feature_distance": round(avg_knn_dist, 3),
            "imputed_fields": missing_optional,
            "explanation": summary_text,
        }


def run_uncertainty_calibration_and_audit(
    train_parquet: Path = PROCESSED_DATA_DIR / "train.parquet",
    val_parquet: Path = PROCESSED_DATA_DIR / "val.parquet",
    test_parquet: Path = PROCESSED_DATA_DIR / "test.parquet",
    hpo_json: Path = DATA_REPORTS_DIR / "hpo_summary.json",
    figures_subdir: Path = FIGURES_DIR / "uncertainty",
    summary_json_path: Path = DATA_REPORTS_DIR / "uncertainty_summary.json",
    report_md_path: Path = REPORTS_DIR / "uncertainty_report.md",
) -> dict[str, Any]:
    """Calibrate conformal intervals on val.parquet and evaluate coverage on locked test.parquet."""
    figures_subdir.mkdir(parents=True, exist_ok=True)
    train_df = pd.read_parquet(train_parquet)
    val_df = pd.read_parquet(val_parquet)
    test_df = pd.read_parquet(test_parquet)
    hpo = json.loads(hpo_json.read_text(encoding="utf-8"))

    champ = instantiate_tuned_model(
        hpo["selected_champion_family"],
        hpo["selected_champion_params"],
        seed=RANDOM_SEED,
    )
    champ.fit(train_df[list(MODEL_FEATURES)], train_df[TARGET_COLUMN].to_numpy(dtype=float))

    unc = CalibratedUncertaintyPredictor(random_seed=RANDOM_SEED)
    unc.fit_from_train_and_calibration(champ, train_df=train_df, cal_df=val_df)

    X_test = test_df[list(MODEL_FEATURES)].copy()
    y_test = test_df[TARGET_COLUMN].to_numpy(dtype=float)
    preds_test = champ.predict(X_test)
    intervals = unc.predict_intervals(X_test, preds_test)

    eval_df = test_df[["district", "area"]].copy()
    eval_df["y_true"] = y_test
    eval_df["y_pred"] = preds_test
    for k, v in intervals.items():
        eval_df[k] = v

    eval_df["covered_80"] = (eval_df["y_true"] >= eval_df["lower_80_usd"]) & (
        eval_df["y_true"] <= eval_df["upper_80_usd"]
    )
    eval_df["covered_90"] = (eval_df["y_true"] >= eval_df["lower_90_usd"]) & (
        eval_df["y_true"] <= eval_df["upper_90_usd"]
    )
    eval_df["width_80_usd"] = eval_df["upper_80_usd"] - eval_df["lower_80_usd"]
    eval_df["width_90_usd"] = eval_df["upper_90_usd"] - eval_df["lower_90_usd"]
    eval_df["rel_width_80_pct"] = (eval_df["width_80_usd"] / eval_df["y_pred"]) * 100.0

    eval_df["price_segment"] = pd.cut(
        eval_df["y_true"],
        bins=[0, 65_000, 110_000, 200_000, 10_000_000],
        labels=["Economy (<$65k)", "Mid-Market ($65k-$110k)", "Upper-Mid ($110k-$200k)", "Luxury (>$200k)"],
    )

    cov_80 = round(float(eval_df["covered_80"].mean() * 100.0), 2)
    cov_90 = round(float(eval_df["covered_90"].mean() * 100.0), 2)

    by_dist: list[dict[str, Any]] = []
    for dname, sub in eval_df.groupby("district"):
        by_dist.append(
            {
                "district": str(dname),
                "count": len(sub),
                "coverage_80_pct": round(float(sub["covered_80"].mean() * 100.0), 1),
                "coverage_90_pct": round(float(sub["covered_90"].mean() * 100.0), 1),
                "median_width_80_usd": round(float(sub["width_80_usd"].median()), 0),
                "median_width_90_usd": round(float(sub["width_90_usd"].median()), 0),
            }
        )
    by_dist.sort(key=lambda r: int(r["count"]), reverse=True)

    by_seg = []
    for sname, sub in eval_df.groupby("price_segment", observed=False):
        if len(sub) == 0:
            continue
        by_seg.append(
            {
                "price_segment": str(sname),
                "count": len(sub),
                "coverage_80_pct": round(float(sub["covered_80"].mean() * 100.0), 1),
                "coverage_90_pct": round(float(sub["covered_90"].mean() * 100.0), 1),
                "mean_width_80_usd": round(float(sub["width_80_usd"].mean()), 0),
                "mean_width_90_usd": round(float(sub["width_90_usd"].mean()), 0),
            }
        )

    # Visualization: Ordered 80% & 90% prediction intervals on 60 sorted test properties
    sns.set_theme(style="whitegrid", palette="deep")
    sub_vis = eval_df[eval_df["y_true"] <= 350_000].sort_values("y_pred").iloc[::4].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(12, 5.5))
    xs = np.arange(len(sub_vis))
    ax.fill_between(
        xs,
        sub_vis["lower_90_usd"] / 1000.0,
        sub_vis["upper_90_usd"] / 1000.0,
        color="#aec7e8",
        alpha=0.45,
        label=f"90% Conformal Interval (Test Cov: {cov_90:.1f}%)",
    )
    ax.fill_between(
        xs,
        sub_vis["lower_80_usd"] / 1000.0,
        sub_vis["upper_80_usd"] / 1000.0,
        color="#1f77b4",
        alpha=0.35,
        label=f"80% Conformal Interval (Test Cov: {cov_80:.1f}%)",
    )
    ax.plot(xs, sub_vis["y_pred"] / 1000.0, color="#1f77b4", lw=1.8, label="Predicted Price")
    ax.scatter(xs, sub_vis["y_true"] / 1000.0, color="#d62728", s=22, zorder=4, label="Actual Test Price")
    ax.set_title("Calibrated Locally-Adaptive Split Conformal Prediction Intervals on Unseen Test Listings")
    ax.set_xlabel("Sorted Test Properties (Sampled Every 4th Listing <= $350k)")
    ax.set_ylabel("Price ($1,000 USD)")
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(figures_subdir / "01_conformal_prediction_intervals.png", dpi=150)
    plt.close(fig)

    summary = {
        "methodology": f"Locally-Adaptive Split Conformal Prediction in log-price space calibrated on val.parquet (n={len(val_df)})",
        "conformal_quantiles": {k: round(v, 4) for k, v in unc.quantiles_.items()},
        "test_marginal_coverage_80_pct": cov_80,
        "test_marginal_coverage_90_pct": cov_90,
        "mean_width_80_usd": round(float(eval_df["width_80_usd"].mean()), 2),
        "median_width_80_usd": round(float(eval_df["width_80_usd"].median()), 2),
        "mean_width_90_usd": round(float(eval_df["width_90_usd"].mean()), 2),
        "median_width_90_usd": round(float(eval_df["width_90_usd"].median()), 2),
        "median_relative_width_80_pct": round(float(eval_df["rel_width_80_pct"].median()), 2),
        "coverage_by_district": by_dist,
        "coverage_by_price_segment": by_seg,
    }
    summary_json_path.parent.mkdir(parents=True, exist_ok=True)
    summary_json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    dist_md = "\n".join(
        f"| {d['district']} | {d['count']} | {d['coverage_80_pct']}% | {d['coverage_90_pct']}% | ${d['median_width_80_usd']:,.0f} | ${d['median_width_90_usd']:,.0f} |"
        for d in by_dist
    )
    seg_md = "\n".join(
        f"| {s['price_segment']} | {s['count']} | {s['coverage_80_pct']}% | {s['coverage_90_pct']}% | ${s['mean_width_80_usd']:,.0f} | ${s['mean_width_90_usd']:,.0f} |"
        for s in by_seg
    )

    md_text = f"""# Model Uncertainty Calibration and Reliability Report (Phase 12)

## 1. Methodology: Locally-Adaptive Split Conformal Prediction
- Real estate errors scale multiplicatively with property price and vary with local market heterogeneity (detached houses vs standard 2-room apartments).
- We fit a local log-residual spread estimator $\\hat{{s}}(x)$ on 5-fold out-of-fold residuals inside `train.parquet` (`n = {len(train_df):,}`), then compute normalized nonconformity scores $\\alpha_i = |\\log y_i - \\log \\hat{{y}}_i| / \\hat{{s}}(x_i)$ on the **held-out calibration split (`val.parquet`, `n = {len(val_df):,}`)** using finite-sample conformal quantiles $\\lceil (n_{{cal}} + 1)(1 - \\alpha) \\rceil$.
- **Zero Fake Confidence Percentages**: We never fabricate arbitrary `"94% confident"` scores. Instead, we return empirically calibrated **80% and 90% USD prediction intervals** alongside a qualitative **Reliability Tier** (`High` / `Moderate` / `Low`) derived from district training support, input completeness, and $k$-NN feature-space distance.

---

## 2. Empirical Coverage on Untouched Locked Test Set (`n = 301`)

| Nominal Target | Actual Test Coverage | Median Interval Width (USD) | Mean Interval Width (USD) |
|---:|---:|---:|---:|
| **80.0%** | **`{cov_80:.2f}%`** | `${summary['median_width_80_usd']:,.0f}` | `${summary['mean_width_80_usd']:,.0f}` |
| **90.0%** | **`{cov_90:.2f}%`** | `${summary['median_width_90_usd']:,.0f}` | `${summary['mean_width_90_usd']:,.0f}` |

---

## 3. Subgroup Coverage by Tashkent District

| District | Test Count | 80% Interval Coverage | 90% Interval Coverage | Median 80% Width | Median 90% Width |
|---|---:|---:|---:|---:|---:|
{dist_md}

---

## 4. Subgroup Coverage by Price Segment

| Price Segment | Test Count | 80% Interval Coverage | 90% Interval Coverage | Mean 80% Width | Mean 90% Width |
|---|---:|---:|---:|---:|---:|
{seg_md}

---

## 5. Honest Appraisal Disclaimer
All point estimates and conformal intervals reflect statistical asking-price distributions from public residential listings and **do not constitute a formal bank, tax, or legal property appraisal**.
"""
    report_md_path.parent.mkdir(parents=True, exist_ok=True)
    report_md_path.write_text(md_text, encoding="utf-8")
    return summary
