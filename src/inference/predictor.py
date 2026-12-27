"""End-to-end reproducible inference predictor enforcing training-serving parity."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.config import ARTIFACTS_DIR
from src.data.dataset_builder import MODEL_FEATURES
from src.inference.model_loader import LoadedArtifactBundle, load_verified_artifact_bundle
from src.inference.output_formatter import format_prediction_response
from src.inference.validation import PropertyInputValidationError, validate_property_payload
from src.models.explainability import explain_single_property


class PropertyPricePredictor:
    """Thread-safe, schema-enforcing inference wrapper over verified model artifacts."""

    def __init__(self, bundle: LoadedArtifactBundle) -> None:
        self.bundle = bundle
        self.feature_order = list(bundle.metadata["feature_order"])
        if self.feature_order != list(MODEL_FEATURES):
            raise RuntimeError("Artifact feature_order mismatch with canonical MODEL_FEATURES.")

    @classmethod
    def from_artifacts_dir(cls, artifacts_dir: Path = ARTIFACTS_DIR) -> PropertyPricePredictor:
        bundle = load_verified_artifact_bundle(artifacts_dir=artifacts_dir)
        return cls(bundle)

    def predict_one(self, payload: dict[str, Any], include_explanation: bool = True) -> dict[str, Any]:
        """Validate input, enforce canonical column ordering, and return full prediction payload."""
        clean_input = validate_property_payload(payload)
        if clean_input["property_type"] != "Apartment":
            raise PropertyInputValidationError(
                [{
                    "field": "property_type",
                    "message": "The current model cannot reliably value houses or townhouses: "
                    "land-lot area is unobserved and type-specific calibration has not been established.",
                }]
            )
        row_df = pd.DataFrame([clean_input], columns=self.feature_order)

        pred_usd = float(self.bundle.model.predict(row_df)[0])
        raw_intervals = self.bundle.uncertainty.predict_intervals(row_df, [pred_usd])
        single_intervals = {k: float(v[0]) for k, v in raw_intervals.items()}
        reliability = self.bundle.uncertainty.assess_reliability(row_df)

        factors = (
            explain_single_property(self.bundle.model, row_df, top_k=5)
            if include_explanation
            else []
        )

        return format_prediction_response(
            normalized_input=clean_input,
            point_price_usd=pred_usd,
            intervals_usd=single_intervals,
            reliability=reliability,
            top_factors=factors,
            metadata=self.bundle.metadata,
        )

    def predict_batch(self, payloads: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Evaluate a batch of records, isolating per-record validation failures cleanly."""
        results: list[dict[str, Any]] = []
        for idx, item in enumerate(payloads):
            try:
                pred = self.predict_one(item, include_explanation=True)
                results.append({"index": idx, "status": "ok", "prediction": pred, "errors": None})
            except PropertyInputValidationError as exc:
                results.append({"index": idx, "status": "error", "prediction": None, "errors": exc.errors})
        return results
