"""Environment-driven FastAPI backend configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from src.config import ARTIFACTS_DIR


def _parse_origins() -> list[str]:
    raw = os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:8501,http://127.0.0.1:8501")
    origins = [o.strip() for o in raw.split(",") if o.strip() and o.strip() != "*"]
    return origins or ["http://localhost:8501", "http://127.0.0.1:8501"]


@dataclass(frozen=True)
class BackendSettings:
    app_name: str = "Tashkent Real Estate Price Prediction API"
    app_version: str = "1.0.0"
    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "production"))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    cors_allowed_origins: list[str] = field(default_factory=_parse_origins)
    artifacts_dir: Path = field(
        default_factory=lambda: Path(os.getenv("MODEL_ARTIFACT_DIR", str(ARTIFACTS_DIR)))
    )
    max_batch_size: int = 100
