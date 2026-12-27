"""Phase 15 tests: verify Streamlit 5-page rendering across UZ/RU/EN, presets, validation, offline resilience, and API integration."""

from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from backend.app.main import create_app
from frontend.streamlit_app.api_client import BackendClientError, RealEstateAPIClient
from frontend.streamlit_app.app import _validate_client_form
from frontend.streamlit_app.i18n import SUPPORTED_LANGS, tr
from src.config import PROJECT_ROOT


def test_multilingual_translations_complete() -> None:
    assert SUPPORTED_LANGS == ("uz", "ru", "en")
    for lang in SUPPORTED_LANGS:
        assert len(tr(lang, "hero_sub")) > 25
        assert len(tr(lang, "btn_predict")) > 5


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


def test_streamlit_all_pages_and_uz_ru_en_languages_render_and_predict() -> None:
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
            at = AppTest.from_file(app_path, default_timeout=35)
            at.run()
            assert not at.exception, f"Home page (uz) raised exception: {at.exception}"

            # Test all 3 languages (uz, ru, en) across pages and submit valuation in Uzbek & Russian!
            for lang_code in ("uz", "ru", "en"):
                at.sidebar.selectbox(key="ui_lang").set_value(lang_code).run()
                assert not at.exception, f"Language '{lang_code}' raised exception: {at.exception}"
                for page_name in ["Home", "Price Predictor", "Market Explorer", "Model Insights", "About"]:
                    at.sidebar.radio(key="ui_page").set_value(page_name).run()
                    assert not at.exception, f"Page '{page_name}' ({lang_code}) raised: {at.exception}"

            # Test preset button + valuation submit in Uzbek
            at.sidebar.selectbox(key="ui_lang").set_value("uz").run()
            at.sidebar.radio(key="ui_page").set_value("Price Predictor").run()
            at.button(key="preset_mira").click().run()
            assert not at.exception
            at.button(key="submit_valuation").click().run()
            assert not at.exception
            metric_labels = [m.label for m in at.metric]
            assert "Estimated Price (USD)" in metric_labels
            assert "Estimated Price (UZS)" in metric_labels

            # Non-apartments keep their selectable category but never call the backend
            # or display a fabricated price. Test all three supported languages.
            for lang_code, property_type in zip(("uz", "ru", "en"), ("House", "Townhouse", "House"), strict=True):
                at.sidebar.selectbox(key="ui_lang").set_value(lang_code).run()
                selector = next(widget for widget in at.selectbox if widget.label == tr(lang_code, "lbl_prop_type"))
                selector.set_value(property_type)
                at.button(key="submit_valuation").click().run()
                assert not at.exception
                assert tr(lang_code, "property_type_abstention") in [w.value for w in at.warning]
                assert "Estimated Price (USD)" not in [m.label for m in at.metric]

            # Regression check: verify Market Explorer street points mode also renders cleanly without error
            at.sidebar.radio(key="ui_page").set_value("Market Explorer").run()
            assert not at.exception
            if len(at.radio(key="market_map_mode").options) > 1:
                at.radio(key="market_map_mode").set_value("points").run()
                assert not at.exception
