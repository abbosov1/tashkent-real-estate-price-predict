"""Response formatting for single and batch Tashkent property price predictions."""

from __future__ import annotations

from typing import Any


def format_prediction_response(
    *,
    normalized_input: dict[str, Any],
    point_price_usd: float,
    intervals_usd: dict[str, float],
    reliability: dict[str, Any],
    top_factors: list[dict[str, Any]],
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Build standardized, unit-explicit prediction output payload."""
    fx_rate = float(metadata["exchange_rate"]["usd_to_uzs"])
    fx_date = str(metadata["exchange_rate"]["official_date"])
    area = float(normalized_input["area"])

    usd_est = round(float(point_price_usd), 2)
    uzs_est = round(usd_est * fx_rate, 0)
    ppsqm_usd = round(usd_est / area, 2)
    ppsqm_uzs = round(uzs_est / area, 0)

    low80 = round(float(intervals_usd["lower_80_usd"]), 2)
    high80 = round(float(intervals_usd["upper_80_usd"]), 2)
    low90 = round(float(intervals_usd["lower_90_usd"]), 2)
    high90 = round(float(intervals_usd["upper_90_usd"]), 2)

    return {
        "estimated_price_usd": usd_est,
        "estimated_price_uzs": uzs_est,
        "price_per_sqm_usd": ppsqm_usd,
        "price_per_sqm_uzs": ppsqm_uzs,
        "exchange_rate": {
            "usd_to_uzs": fx_rate,
            "official_date": fx_date,
            "source": metadata["exchange_rate"]["source"],
        },
        "prediction_interval_80_usd": {
            "lower": low80,
            "upper": high80,
            "lower_uzs": round(low80 * fx_rate, 0),
            "upper_uzs": round(high80 * fx_rate, 0),
        },
        "prediction_interval_90_usd": {
            "lower": low90,
            "upper": high90,
            "lower_uzs": round(low90 * fx_rate, 0),
            "upper_uzs": round(high90 * fx_rate, 0),
        },
        "reliability": reliability,
        "top_influencing_factors": top_factors,
        "property_summary": normalized_input,
        "model_version": str(metadata["model_version"]),
        "model_name": str(metadata["model_name"]),
    }
