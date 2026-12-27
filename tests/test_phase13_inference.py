"""Phase 13 tests: verify artifact serialization, SHA-256 tamper protection, training-serving parity, and validation."""

from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.config import ARTIFACTS_DIR, PROCESSED_DATA_DIR
from src.data.dataset_builder import MODEL_FEATURES
from src.inference.model_loader import UntrustedArtifactError, load_verified_artifact_bundle
from src.inference.predictor import PropertyPricePredictor
from src.inference.validation import PropertyInputValidationError, validate_property_payload


def test_inference_input_validation_rejects_invalid_payloads() -> None:
    with pytest.raises(PropertyInputValidationError) as exc1:
        validate_property_payload({"area": -15, "district": "Chilonzor"})
    assert any(e["field"] == "area" for e in exc1.value.errors)

    with pytest.raises(PropertyInputValidationError) as exc2:
        validate_property_payload({"area": 75, "district": "Manhattan"})
    assert any(e["field"] == "district" for e in exc2.value.errors)

    with pytest.raises(PropertyInputValidationError) as exc3:
        validate_property_payload({"area": 75, "district": "Chilonzor", "floor": 12, "total_floors": 9})
    assert any(e["field"] == "floor" for e in exc3.value.errors)

    with pytest.raises(PropertyInputValidationError) as exc4:
        validate_property_payload({"area": 75, "district": "Chilonzor", "latitude": 41.30})
    assert any(e["field"] == "coordinates" for e in exc4.value.errors)


def test_predictor_training_serving_parity_and_feature_order_invariance() -> None:
    predictor = PropertyPricePredictor.from_artifacts_dir(ARTIFACTS_DIR)
    test_df = pd.read_parquet(PROCESSED_DATA_DIR / "test.parquet").head(10)

    batch_preds = predictor.bundle.model.predict(test_df[list(MODEL_FEATURES)])
    for i in range(len(test_df)):
        row_dict = test_df[list(MODEL_FEATURES)].iloc[i].to_dict()
        # Clean NA values into None for JSON-like dictionary input
        clean_dict = {k: (None if pd.isna(v) else v) for k, v in row_dict.items()}
        # Reverse key order to confirm zero feature-order mismatch sensitivity
        reversed_dict = dict(reversed(list(clean_dict.items())))
        if clean_dict["property_type"] != "Apartment":
            with pytest.raises(PropertyInputValidationError):
                predictor.predict_one(reversed_dict)
            continue
        res = predictor.predict_one(reversed_dict)
        assert np.isclose(res["estimated_price_usd"], round(float(batch_preds[i]), 2), atol=0.05)
        assert res["prediction_interval_80_usd"]["lower"] < res["estimated_price_usd"] < res["prediction_interval_80_usd"]["upper"]
        assert res["prediction_interval_90_usd"]["lower"] <= res["prediction_interval_80_usd"]["lower"]
        assert res["prediction_interval_90_usd"]["upper"] >= res["prediction_interval_80_usd"]["upper"]


def test_tampered_model_artifact_rejected_before_deserialization(tmp_path: Path) -> None:
    copied = tmp_path / "artifacts"
    shutil.copytree(ARTIFACTS_DIR, copied)

    # Corrupt 1 byte of the serialized model file
    model_files = list((copied / "models").glob("champion_model_*.joblib"))
    assert len(model_files) == 1
    data = bytearray(model_files[0].read_bytes())
    data[-1] ^= 0xFF
    model_files[0].write_bytes(bytes(data))

    with pytest.raises(UntrustedArtifactError):
        load_verified_artifact_bundle(copied)
