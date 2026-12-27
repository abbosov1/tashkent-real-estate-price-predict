"""Inference service managing cached predictor lifecycle for FastAPI."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from backend.app.core.exceptions import ModelUnavailableError
from src.config import TASHKENT_DISTRICTS
from src.inference.predictor import PropertyPricePredictor

logger = logging.getLogger(__name__)


class PredictionService:
    """Loads verified model artifacts once at startup and serves predictions."""

    def __init__(self, artifacts_dir: Path) -> None:
        self.artifacts_dir = artifacts_dir
        self._predictor: PropertyPricePredictor | None = None

    def load(self) -> None:
        try:
            self._predictor = PropertyPricePredictor.from_artifacts_dir(self.artifacts_dir)
            logger.info(
                "Loaded verified model %s (version=%s)",
                self._predictor.bundle.metadata.get("model_name"),
                self._predictor.bundle.metadata.get("model_version"),
            )
        except Exception as exc:
            logger.error("Model bundle failed to load during startup: %s", type(exc).__name__)
            self._predictor = None

    @property
    def is_available(self) -> bool:
        return self._predictor is not None

    @property
    def model_version(self) -> str | None:
        if self._predictor is None:
            return None
        return str(self._predictor.bundle.metadata.get("model_version"))

    def _require_predictor(self) -> PropertyPricePredictor:
        if self._predictor is None:
            raise ModelUnavailableError("Model artifact is not loaded.")
        return self._predictor

    def get_supported_districts(self) -> list[str]:
        if self._predictor is not None:
            return list(self._predictor.bundle.metadata["supported_districts"])
        return list(TASHKENT_DISTRICTS)

    def get_model_info(self) -> dict[str, Any]:
        pred = self._require_predictor()
        meta = pred.bundle.metadata
        return {
            "model_type": str(meta["model_family"]),
            "model_name": str(meta["model_name"]),
            "model_version": str(meta["model_version"]),
            "training_date": str(meta["exported_at"]),
            "dataset_version": str(meta["dataset_version"]),
            "supported_districts": list(meta["supported_districts"]),
            "supported_features": list(meta["feature_order"]),
            "supported_building_types": list(meta["supported_building_types"]),
            "supported_property_types": [ptype for ptype in meta["supported_property_types"] if ptype == "Apartment"],
            "supported_conditions": list(meta["supported_conditions"]),
            "exchange_rate": dict(meta["exchange_rate"]),
            "evaluation_metadata": {
                "train_rows": meta["train_rows"],
                "calibration_rows": meta["calibration_rows"],
                "validation_metrics": meta["validation_metrics"],
                "test_metrics": meta["test_metrics"],
                "uncertainty_calibration": meta["uncertainty_calibration"],
            },
        }

    def predict_single(self, payload: dict[str, Any]) -> dict[str, Any]:
        pred = self._require_predictor()
        return pred.predict_one(payload, include_explanation=True)

    def predict_batch(self, records: list[dict[str, Any]]) -> dict[str, Any]:
        pred = self._require_predictor()
        results = pred.predict_batch(records)
        succeeded = sum(1 for r in results if r["status"] == "ok")
        return {
            "total": len(results),
            "succeeded": succeeded,
            "failed": len(results) - succeeded,
            "results": results,
        }
