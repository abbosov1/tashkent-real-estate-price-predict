"""Aggregated, privacy-safe analytical summaries for Market Explorer and Model Insights."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.config import DATA_REPORTS_DIR


def load_json_report(filename: str, reports_dir: Path = DATA_REPORTS_DIR) -> dict[str, Any]:
    path = reports_dir / filename
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))
