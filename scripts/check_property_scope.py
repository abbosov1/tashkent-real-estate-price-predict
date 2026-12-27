"""Offline API and Streamlit contract smoke test; no data or ML artifacts needed.

Stub only the heavyweight model loader and SHAP dependency; exercise real serving
routes, canonical validation, response formatting, mixed batch and UI widgets.
Run as a separate process: python -m scripts.check_property_scope
"""
from __future__ import annotations

import sys
import unittest
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from src.config import PROJECT_ROOT
from src.data.dataset_builder import MODEL_FEATURES

loader = ModuleType("src.inference.model_loader")
loader.LoadedArtifactBundle = SimpleNamespace
loader.load_verified_artifact_bundle = Mock()
explainer = ModuleType("src.models.explainability")
explainer.explain_single_property = Mock(return_value=[])


class PropertyScopeSmoke(unittest.TestCase):
    def test_api_and_ui_contract(self) -> None:
        # These modules are only patched in this standalone smoke-test process.
        with patch.dict(sys.modules, {
            "src.inference.model_loader": loader,
            "src.models.explainability": explainer,
        }):
            from backend.app.main import create_app
            from frontend.streamlit_app.api_client import RealEstateAPIClient
            from frontend.streamlit_app.i18n import tr

            model = Mock()
            model.predict.return_value = [100000.0]
            uncertainty = Mock()
            uncertainty.predict_intervals.return_value = {
                "lower_80_usd": [90000.0], "upper_80_usd": [110000.0],
                "lower_90_usd": [85000.0], "upper_90_usd": [115000.0],
            }
            uncertainty.assess_reliability.return_value = {
                "reliability_level": "Moderate",
                "district_training_count": 100,
                "knn_feature_distance": 0.2,
                "imputed_fields": [],
                "explanation": "Smoke-test stub only",
            }
            metadata = {
                "feature_order": list(MODEL_FEATURES),
                "supported_property_types": ["Apartment", "House", "Townhouse"],
                "supported_districts": ["Chilonzor"],
                "supported_building_types": ["Unknown"],
                "supported_conditions": ["Unknown"],
                "exchange_rate": {"usd_to_uzs": 12000, "official_date": "stub", "source": "stub"},
                "model_version": "1.1.0", "model_name": "Stub", "model_family": "Stub",
                "exported_at": "stub", "dataset_version": "stub", "train_rows": 0,
                "calibration_rows": 0, "validation_metrics": {}, "test_metrics": {},
                "uncertainty_calibration": {},
            }
            loader.load_verified_artifact_bundle.return_value = SimpleNamespace(
                metadata=metadata, model=model, uncertainty=uncertainty
            )
            apt = {"area": 75.0, "rooms": 3, "district": "Chilonzor"}
            with TestClient(create_app()) as client:
                self.assertEqual(client.get("/model/info").json()["supported_property_types"], ["Apartment"])
                for ptype in ("House", "Townhouse", " hOuSe "):
                    result = client.post("/predict", json={**apt, "property_type": ptype})
                    self.assertEqual(result.status_code, 422)
                    self.assertEqual(result.json()["details"][0]["field"], "property_type")
                    self.assertNotIn("estimated_price_usd", result.json())
                model.predict.assert_not_called()
                baseline = client.post("/predict", json=apt)
                self.assertEqual(baseline.status_code, 200)
                self.assertEqual(baseline.json()["estimated_price_usd"], 100000.0)
                batch = client.post("/predict/batch", json={"records": [
                    {**apt, "property_type": "House"}, apt, {**apt, "property_type": "Townhouse"},
                ]})
                self.assertEqual(batch.status_code, 200)
                self.assertEqual([r["status"] for r in batch.json()["results"]], ["error", "ok", "error"])
                self.assertEqual(model.predict.call_count, 2)

            with (
                patch.object(RealEstateAPIClient, "get_health", return_value={"model_available": True, "model_version": "1.1.0"}),
                patch.object(RealEstateAPIClient, "get_districts", return_value=["Chilonzor"]),
                patch.object(RealEstateAPIClient, "predict") as mock_predict,
            ):
                at = AppTest.from_file(str(PROJECT_ROOT / "frontend/streamlit_app/app.py"), default_timeout=35)
                at.query_params["page"] = "Price Predictor"
                at.run()
                self.assertFalse(at.exception)
                for lang, prop in (("uz", "House"), ("ru", "Townhouse"), ("en", "House")):
                    at.sidebar.selectbox(key="ui_lang").set_value(lang).run()
                    selector = next(widget for widget in at.selectbox if widget.label == tr(lang, "lbl_prop_type"))
                    selector.set_value(prop)
                    at.button(key="submit_valuation").click().run()
                    self.assertFalse(at.exception)
                    self.assertIn(tr(lang, "property_type_abstention"), [w.value for w in at.warning])
                    self.assertNotIn("Estimated Price (USD)", [m.label for m in at.metric])
                mock_predict.assert_not_called()


if __name__ == "__main__":
    unittest.main()
