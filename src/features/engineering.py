"""Leakage-free Scikit-learn feature engineering transformer for Tashkent real estate."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

from src.data.dataset_builder import CATEGORICAL_FEATURES, MODEL_FEATURES, NUMERIC_FEATURES

# Official civic center of Tashkent: Amir Temur Square
TASHKENT_CENTER_LAT = 41.311081
TASHKENT_CENTER_LON = 69.279737

ENGINEERED_NUMERIC_FEATURES: tuple[str, ...] = (
    "area",
    "log_area",
    "rooms",
    "area_per_room",
    "floor",
    "total_floors",
    "floor_ratio",
    "floors_remaining_above",
    "is_first_floor",
    "is_top_floor",
    "is_high_rise",
    "latitude",
    "longitude",
    "dist_to_center_km",
    "bearing_sin",
    "bearing_cos",
    "area_vs_district_median",
    "rooms_missing",
    "floor_missing",
    "total_floors_missing",
    "coord_missing",
)

ENGINEERED_CATEGORICAL_FEATURES: tuple[str, ...] = (
    "district",
    "building_type",
    "property_type",
    "condition",
    "district_x_btype",
    "btype_x_condition",
)

ALL_ENGINEERED_FEATURES: tuple[str, ...] = (
    ENGINEERED_NUMERIC_FEATURES + ENGINEERED_CATEGORICAL_FEATURES
)


def _haversine_km_vec(lat: np.ndarray, lon: np.ndarray, ref_lat: float, ref_lon: float) -> np.ndarray:
    r = 6371.0
    phi1 = np.radians(lat)
    phi2 = math.radians(ref_lat)
    dphi = math.radians(ref_lat) - phi1
    dlambda = np.radians(ref_lon - lon)
    a = np.sin(dphi / 2.0) ** 2 + np.cos(phi1) * math.cos(phi2) * np.sin(dlambda / 2.0) ** 2
    return 2.0 * r * np.arctan2(np.sqrt(a), np.sqrt(np.maximum(1.0 - a, 0.0)))


def _bearing_sin_cos(lat: np.ndarray, lon: np.ndarray, ref_lat: float, ref_lon: float) -> tuple[np.ndarray, np.ndarray]:
    """Azimuth angle from city center to property encoded smoothly via sin/cos."""
    dlat = lat - ref_lat
    dlon = (lon - ref_lon) * math.cos(math.radians(ref_lat))
    angle = np.arctan2(dlat, dlon)
    return np.sin(angle), np.cos(angle)


class TashkentFeatureEngineer(BaseEstimator, TransformerMixin):
    """
    Domain feature transformer fit strictly on training folds.
    Learns training-only district coordinate centroids, district median areas, and numeric medians
    so online inference with missing optional coordinates or floors matches training exactly.
    """

    def __init__(self, include_interactions: bool = True) -> None:
        self.include_interactions = include_interactions

    def fit(self, X: pd.DataFrame, y: Any = None) -> TashkentFeatureEngineer:
        df = X[list(MODEL_FEATURES)].copy()
        for c in NUMERIC_FEATURES:
            df[c] = pd.to_numeric(df[c], errors="coerce")

        self.global_medians_: dict[str, float] = {
            "area": float(df["area"].median()),
            "rooms": float(df["rooms"].median()) if df["rooms"].notna().any() else 2.0,
            "floor": float(df["floor"].median()) if df["floor"].notna().any() else 4.0,
            "total_floors": float(df["total_floors"].median()) if df["total_floors"].notna().any() else 9.0,
            "latitude": float(df["latitude"].median()) if df["latitude"].notna().any() else TASHKENT_CENTER_LAT,
            "longitude": float(df["longitude"].median()) if df["longitude"].notna().any() else TASHKENT_CENTER_LON,
        }

        self.district_centroids_: dict[str, tuple[float, float]] = {}
        self.district_median_area_: dict[str, float] = {}
        for dist_name, gdf in df.groupby("district"):
            d_key = str(dist_name)
            lat_med = float(gdf["latitude"].median()) if gdf["latitude"].notna().any() else self.global_medians_["latitude"]
            lon_med = float(gdf["longitude"].median()) if gdf["longitude"].notna().any() else self.global_medians_["longitude"]
            area_med = float(gdf["area"].median()) if gdf["area"].notna().any() else self.global_medians_["area"]
            self.district_centroids_[d_key] = (lat_med, lon_med)
            self.district_median_area_[d_key] = max(area_med, 10.0)

        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        df = X[list(MODEL_FEATURES)].copy()
        for c in NUMERIC_FEATURES:
            df[c] = pd.to_numeric(df[c], errors="coerce").astype("float64")
        for c in CATEGORICAL_FEATURES:
            df[c] = df[c].fillna("Unknown").astype(str)

        rooms_missing = df["rooms"].isna().astype("float64")
        floor_missing = df["floor"].isna().astype("float64")
        total_floors_missing = df["total_floors"].isna().astype("float64")
        coord_missing = (df["latitude"].isna() | df["longitude"].isna()).astype("float64")

        area = df["area"].fillna(self.global_medians_["area"]).clip(lower=5.0)
        # Impute missing rooms roughly proportional to area if missing, else training median
        approx_rooms = np.clip(np.round(area / 28.0), 1.0, 8.0)
        rooms = df["rooms"].fillna(pd.Series(approx_rooms, index=df.index)).clip(lower=1.0)

        is_house = df["property_type"].isin(["House", "Townhouse"])
        default_tf = pd.Series(np.where(is_house, 2.0, self.global_medians_["total_floors"]), index=df.index)
        total_floors = df["total_floors"].fillna(default_tf).clip(lower=1.0)

        default_fl = pd.Series(np.where(is_house, 1.0, np.minimum(self.global_medians_["floor"], total_floors)), index=df.index)
        floor = df["floor"].fillna(default_fl).clip(lower=1.0)
        total_floors = np.maximum(total_floors, floor)

        # Coordinate fallback to training district centroid when missing
        lat_vals = df["latitude"].to_numpy(dtype=float).copy()
        lon_vals = df["longitude"].to_numpy(dtype=float).copy()
        dists = df["district"].tolist()
        for idx in range(len(df)):
            if np.isnan(lat_vals[idx]) or np.isnan(lon_vals[idx]):
                clat, clon = self.district_centroids_.get(
                    dists[idx],
                    (self.global_medians_["latitude"], self.global_medians_["longitude"]),
                )
                lat_vals[idx] = clat
                lon_vals[idx] = clon

        dist_center = _haversine_km_vec(lat_vals, lon_vals, TASHKENT_CENTER_LAT, TASHKENT_CENTER_LON)
        b_sin, b_cos = _bearing_sin_cos(lat_vals, lon_vals, TASHKENT_CENTER_LAT, TASHKENT_CENTER_LON)

        dist_med_area = np.array(
            [self.district_median_area_.get(d, self.global_medians_["area"]) for d in dists],
            dtype=float,
        )

        out = pd.DataFrame(
            {
                "area": area.to_numpy(dtype=float),
                "log_area": np.log1p(area.to_numpy(dtype=float)),
                "rooms": rooms.to_numpy(dtype=float),
                "area_per_room": (area / rooms).to_numpy(dtype=float),
                "floor": floor.to_numpy(dtype=float),
                "total_floors": total_floors.to_numpy(dtype=float),
                "floor_ratio": (floor / total_floors).to_numpy(dtype=float),
                "floors_remaining_above": (total_floors - floor).to_numpy(dtype=float),
                "is_first_floor": (floor == 1).astype(float).to_numpy(),
                "is_top_floor": ((floor == total_floors) & (total_floors > 1)).astype(float).to_numpy(),
                "is_high_rise": (total_floors >= 12).astype(float).to_numpy(),
                "latitude": lat_vals,
                "longitude": lon_vals,
                "dist_to_center_km": dist_center,
                "bearing_sin": b_sin,
                "bearing_cos": b_cos,
                "area_vs_district_median": area.to_numpy(dtype=float) / dist_med_area,
                "rooms_missing": rooms_missing.to_numpy(dtype=float),
                "floor_missing": floor_missing.to_numpy(dtype=float),
                "total_floors_missing": total_floors_missing.to_numpy(dtype=float),
                "coord_missing": coord_missing.to_numpy(dtype=float),
                "district": df["district"].to_numpy(dtype=str),
                "building_type": df["building_type"].to_numpy(dtype=str),
                "property_type": df["property_type"].to_numpy(dtype=str),
                "condition": df["condition"].to_numpy(dtype=str),
            },
            index=df.index,
        )
        if self.include_interactions:
            out["district_x_btype"] = out["district"] + "__" + out["building_type"]
            out["btype_x_condition"] = out["building_type"] + "__" + out["condition"]

        return out
