"""Phase 16 comprehensive QA, end-to-end integration, and security verification tests."""

from __future__ import annotations

import re

from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient

from backend.app.main import create_app
from src.config import PROJECT_ROOT


def test_security_no_hardcoded_secrets_debug_or_wildcard_cors() -> None:
    app = create_app()
    assert app.debug is False, "FastAPI debug mode must be disabled in production"

    cors_mw = [m for m in app.user_middleware if m.cls is CORSMiddleware]
    assert len(cors_mw) == 1
    origins_raw = cors_mw[0].kwargs.get("allow_origins")
    origins = list(origins_raw) if isinstance(origins_raw, (list, tuple)) else []
    assert "*" not in origins, "Wildcard CORS origin '*' is prohibited"
    assert cors_mw[0].kwargs.get("allow_credentials") is False

    # Scan Python source files for accidental secret assignments
    secret_pattern = re.compile(
        r"(?:api_key|secret_key|password|access_token)\s*=\s*['\"][A-Za-z0-9_\-]{16,}['\"]",
        re.IGNORECASE,
    )
    for py_file in list((PROJECT_ROOT / "src").rglob("*.py")) + list((PROJECT_ROOT / "backend").rglob("*.py")) + list((PROJECT_ROOT / "frontend").rglob("*.py")):
        txt = py_file.read_text(encoding="utf-8")
        assert not secret_pattern.search(txt), f"Potential hardcoded secret in {py_file}"


def test_security_path_traversal_and_malformed_api_inputs_rejected() -> None:
    with TestClient(create_app()) as client:
        malicious_inputs = [
            {"area": 75.0, "district": "../../etc/passwd"},
            {"area": 75.0, "district": "Chilonzor", "extra_injected_field": "drop table"},
            {"area": 75.0, "district": "Chilonzor", "condition": "<script>alert(1)</script>"},
        ]
        for payload in malicious_inputs:
            resp = client.post("/predict", json=payload)
            assert resp.status_code == 422
            assert "/media/" not in resp.text
            assert "Traceback" not in resp.text


def test_full_end_to_end_prediction_workflow_consistency() -> None:
    """
    Verify: User Input -> FastAPI -> Validation -> Feature Engineering -> Champion ML Model ->
    Conformal Calibration & TreeSHAP -> Formatted USD/UZS Output.
    """
    with TestClient(create_app()) as client:
        # Compare 2-room peripheral Sergeli apartment vs 4-room central Yakkasaroy apartment
        sergeli_req = {
            "area": 55.0,
            "rooms": 2,
            "district": "Sergeli",
            "floor": 4,
            "total_floors": 9,
            "building_type": "Secondary",
            "property_type": "Apartment",
            "condition": "Needs renovation",
        }
        yakkasaroy_req = {
            "area": 115.0,
            "rooms": 4,
            "district": "Yakkasaroy",
            "floor": 6,
            "total_floors": 12,
            "building_type": "New building",
            "property_type": "Apartment",
            "condition": "Euro / Modern",
        }
        r_low = client.post("/predict", json=sergeli_req)
        r_high = client.post("/predict", json=yakkasaroy_req)
        assert r_low.status_code == 200 and r_high.status_code == 200

        b_low = r_low.json()
        b_high = r_high.json()

        # Economic monotonicity sanity check on real trained model
        assert b_high["estimated_price_usd"] > b_low["estimated_price_usd"] * 1.5
        assert b_high["price_per_sqm_usd"] > b_low["price_per_sqm_usd"]
        assert b_low["prediction_interval_80_usd"]["lower"] < b_low["estimated_price_usd"] < b_low["prediction_interval_80_usd"]["upper"]
        assert b_high["prediction_interval_90_usd"]["lower"] < b_high["estimated_price_usd"] < b_high["prediction_interval_90_usd"]["upper"]
