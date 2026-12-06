"""Phase 15 tests: verify Streamlit 5-page rendering, validation, offline resilience, and API integration."""

from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from backend.app.main import create_app
from frontend.streamlit_app.api_client import BackendClientError, RealEstateAPIClient
from frontend.streamlit_app.app import _validate_client_form
from src.config import PROJECT_ROOT


def test_client_side_form_validation() -> None:
    errs_ok = _validate_client_form(
        area=75.0,
        rooms=3,
        floor=4,
        total_floors=9,
        property_type="Apartment",
        use_coords=True,
        lat=41.285,
        lon=69.205,
    )
    assert errs_ok == []

    errs_bad = _validate_client_form(
        area=75.0,
        rooms=3,
        floor=12,
        total_floors=9,
        property_type="Apartment",
        use_coords=True,
        lat=55.0,
        lon=69.205,
    )
    assert len(errs_bad) == 2


def test_api_client_graceful_offline_handling() -> None:
    offline_client = RealEstateAPIClient(base_url="http://127.0.0.1:59999", timeout=0.5)
    health = offline_client.get_health()
    assert health["status"] == "unreachable"
    assert health["model_available"] is False

    try:
        offline_client.predict({"area": 75.0, "district": "Chilonzor"})
        raise AssertionError("Expected BackendClientError when backend is offline")
    except BackendClientError as exc:
        assert "Unable to reach FastAPI" in str(exc)


def test_streamlit_all_five_pages_render_and_predict_via_fastapi() -> None:
    fastapi_app = create_app()
    with TestClient(fastapi_app) as tc:

        def _mock_health(self: RealEstateAPIClient) -> dict:
            return tc.get("/health").json()

        def _mock_districts(self: RealEstateAPIClient) -> list[str]:
            return tc.get("/districts").json()["districts"]

        def _mock_info(self: RealEstateAPIClient) -> dict:
            return tc.get("/model/info").json()

        def _mock_predict(self: RealEstateAPIClient, payload: dict) -> dict:
            r = tc.post("/predict", json=payload)
            assert r.status_code == 200
            return r.json()

        with (
            patch.object(RealEstateAPIClient, "get_health", _mock_health),
            patch.object(RealEstateAPIClient, "get_districts", _mock_districts),
            patch.object(RealEstateAPIClient, "get_model_info", _mock_info),
            patch.object(RealEstateAPIClient, "predict", _mock_predict),
        ):
            app_path = str(PROJECT_ROOT / "frontend" / "streamlit_app" / "app.py")
            at = AppTest.from_file(app_path, default_timeout=30)
            at.run()
            assert not at.exception, f"Home page raised exception: {at.exception}"

            for page_name in ["Price Predictor", "Market Explorer", "Model Insights", "About"]:
                at.sidebar.radio[0].set_value(page_name).run()
                assert not at.exception, f"Page '{page_name}' raised exception: {at.exception}"

            # Submit prediction form on Price Predictor page and verify real API estimate renders
            at.sidebar.radio[0].set_value("Price Predictor").run()
            at.button[0].click().run()
            assert not at.exception
            metric_labels = [m.label for m in at.metric]
            assert "Estimated Price (USD)" in metric_labels
            assert "Estimated Price (UZS)" in metric_labels
