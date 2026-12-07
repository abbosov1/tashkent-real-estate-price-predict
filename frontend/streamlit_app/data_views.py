"""Aggregated, privacy-safe analytical summaries and spatial points for Market Explorer."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from src.config import DATA_REPORTS_DIR, PROCESSED_DATA_DIR


def load_json_report(filename: str, reports_dir: Path = DATA_REPORTS_DIR) -> dict[str, Any]:
    path = reports_dir / filename
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def load_spatial_listings(parquet_path: str | None = None) -> pd.DataFrame:
    """Load privacy-safe geocoded listing points for interactive map rendering."""
    path = Path(parquet_path) if parquet_path else (PROCESSED_DATA_DIR / "modeling_dataset.parquet")
    if not path.is_file():
        return pd.DataFrame()
    cols = [
        "district",
        "property_type",
        "building_type",
        "area",
        "rooms",
        "price_usd",
        "latitude",
        "longitude",
    ]
    df = pd.read_parquet(path, columns=cols).dropna(subset=["latitude", "longitude", "price_usd", "area"]).copy()
    df["ppsqm_usd"] = (df["price_usd"] / df["area"]).round(0)
    # Deduplicate exact identical coordinate+price rows for cleaner WebGL rendering
    df = df.drop_duplicates(subset=["latitude", "longitude", "price_usd", "area"]).reset_index(drop=True)
    return df
