"""Regression evaluation metrics for Tashkent property price prediction."""

from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    mean_absolute_error,
    median_absolute_error,
    r2_score,
    root_mean_squared_error,
)


def compute_regression_metrics(
    y_true: np.ndarray | list[float],
    y_pred: np.ndarray | list[float],
) -> dict[str, float]:
    """
    Compute standard USD and relative error metrics.
    Note: MAPE is well-defined here because validated residential sale prices are strictly >= $8,000,
    though MAPE penalizes over-predictions on lower-priced properties more heavily than under-predictions;
    we therefore report both MAPE and symmetric/robust Median Percentage Error (MdAPE) + threshold hits.
    """
    yt = np.asarray(y_true, dtype=float)
    yp = np.maximum(np.asarray(y_pred, dtype=float), 1000.0)

    abs_err = np.abs(yt - yp)
    rel_err = abs_err / np.maximum(yt, 1.0)

    return {
        "mae_usd": round(float(mean_absolute_error(yt, yp)), 2),
        "rmse_usd": round(float(root_mean_squared_error(yt, yp)), 2),
        "r2": round(float(r2_score(yt, yp)), 4),
        "medae_usd": round(float(median_absolute_error(yt, yp)), 2),
        "mape_pct": round(float(np.mean(rel_err) * 100.0), 2),
        "mdape_pct": round(float(np.median(rel_err) * 100.0), 2),
        "within_10pct": round(float(np.mean(rel_err <= 0.10) * 100.0), 2),
        "within_15pct": round(float(np.mean(rel_err <= 0.15) * 100.0), 2),
        "within_20pct": round(float(np.mean(rel_err <= 0.20) * 100.0), 2),
    }
