"""Comprehensive FastAPI backend test suite covering valid, invalid, batch, missing-model, and exception paths."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import create_app


def test_health_districts_and_model_info_endpoints() -> None:
    with TestClient(create_app()) as client:
        r_health = client.get("/health")
        assert r_health.status_code == 200
        h_body = r_health.json()
        assert h_body["status"] == "ok"
        assert h_body["model_available"] is True
        assert h_body["model_version"] in {"1.0.0", "1.1.0"}

        r_dist = client.get("/districts")
        assert r_dist.status_code == 200
        d_body = r_dist.json()
        assert d_body["count"] == 12
        assert "Chilonzor" in d_body["districts"]

        r_info = client.get("/model/info")
        assert r_info.status_code == 200
        info = r_info.json()
        assert info["model_version"] in {"1.0.0", "1.1.0"}
        assert info["supported_property_types"] == ["Apartment"]
        assert len(info["supported_features"]) == 10
        assert "test_metrics" in info["evaluation_metadata"]

        r_openapi = client.get("/openapi.json")
        assert r_openapi.status_code == 200
        assert "/predict" in r_openapi.json()["paths"]


def test_single_prediction_and_input_validation_errors() -> None:
    with TestClient(create_app()) as client:
        valid_payload = {
            "area": 75.0,
            "rooms": 3,
            "district": "Chilonzor",
            "floor": 4,
            "total_floors": 9,
            "building_type": "New building",
            "property_type": "Apartment",
            "condition": "Euro / Modern",
        }
        r = client.post("/predict", json=valid_payload)
        assert r.status_code == 200
        body = r.json()
        assert body["estimated_price_usd"] > 20_000
        assert body["estimated_price_uzs"] > body["estimated_price_usd"] * 10_000
        assert body["price_per_sqm_usd"] > 300
        assert body["prediction_interval_80_usd"]["lower"] < body["estimated_price_usd"]
        assert body["reliability"]["reliability_level"] in {"High", "Moderate", "Low"}
        assert len(body["top_influencing_factors"]) >= 3

        # Unsupported district -> 422
        r_bad_dist = client.post("/predict", json={**valid_payload, "district": "Samarkand"})
        assert r_bad_dist.status_code == 422

        # Floor > total_floors -> 422
        r_bad_fl = client.post("/predict", json={**valid_payload, "floor": 14, "total_floors": 9})
        assert r_bad_fl.status_code == 422

        # Negative area -> 422
        r_bad_area = client.post("/predict", json={**valid_payload, "area": -50})
        assert r_bad_area.status_code == 422

        # Missing required field -> 422
        r_missing = client.post("/predict", json={"rooms": 2})
        assert r_missing.status_code == 422


def test_batch_prediction_isolates_invalid_records() -> None:
    with TestClient(create_app()) as client:
        batch_payload = {
            "records": [
                {
                    "area": 62.0,
                    "rooms": 2,
                    "district": "Yunusobod",
                    "floor": 5,
                    "total_floors": 9,
                    "building_type": "Secondary",
                },
                {
                    "area": -10.0,  # invalid
                    "district": "UnknownCity",
                },
                {
                    "area": 110.0,
                    "rooms": 4,
                    "district": "Mirabad",
                    "floor": 7,
                    "total_floors": 12,
                    "building_type": "New building",
                    "condition": "Euro / Modern",
                },
            ]
        }
        r = client.post("/predict/batch", json=batch_payload)
        assert r.status_code == 200
        body = r.json()
        assert body["total"] == 3
        assert body["succeeded"] == 2
        assert body["failed"] == 1
        assert body["results"][0]["status"] == "ok"
        assert body["results"][1]["status"] == "error"
        assert body["results"][1]["errors"] is not None
        assert body["results"][2]["status"] == "ok"


def test_missing_model_artifact_and_sanitized_500_exception(tmp_path: Path) -> None:
    # 1. Missing model artifact directory -> /health reports degraded, /predict returns 503 without path leak
    empty_art = tmp_path / "empty_artifacts"
    empty_art.mkdir()
    with TestClient(create_app(artifacts_dir=empty_art)) as client_missing:
        rh = client_missing.get("/health")
        assert rh.status_code == 200
        assert rh.json()["status"] == "degraded"
        assert rh.json()["model_available"] is False

        rp = client_missing.post("/predict", json={"area": 60.0, "district": "Chilonzor"})
        assert rp.status_code == 503
        assert str(tmp_path) not in rp.text

    # 2. Unexpected runtime error -> sanitized 500 JSON without filesystem paths
    app = create_app()
    with TestClient(app, raise_server_exceptions=False) as client_err:
        with patch.object(
            app.state.prediction_service,
            "predict_single",
            side_effect=RuntimeError("/secret/internal/path/crash"),
        ):
            r500 = client_err.post("/predict", json={"area": 60.0, "district": "Chilonzor"})
            assert r500.status_code == 500
            assert "/secret/internal/path" not in r500.text
            assert r500.json()["error"] == "internal_server_error"


def test_non_apartment_abstention_and_batch_isolation() -> None:
    with TestClient(create_app()) as client:
        apartment = {"area": 75.0, "district": "Chilonzor", "rooms": 3}
        baseline = client.post("/predict", json=apartment)
        assert baseline.status_code == 200
        for ptype in ("House", "Townhouse", " hOuSe "):
            response = client.post("/predict", json={**apartment, "property_type": ptype})
            assert response.status_code == 422
            assert response.json()["details"][0]["field"] == "property_type"
            assert "land-lot area" in response.json()["details"][0]["message"]
            assert "estimated_price_usd" not in response.json()
        response = client.post(
            "/predict/batch",
            json={"records": [
                {**apartment, "property_type": "House"},
                apartment,
                {**apartment, "property_type": "Townhouse"},
            ]},
        )
        assert response.status_code == 200
        result = response.json()
        assert result["succeeded"] == 1 and result["failed"] == 2
        assert [row["status"] for row in result["results"]] == ["error", "ok", "error"]
        assert result["results"][0]["prediction"] is None
        assert result["results"][2]["prediction"] is None
        assert result["results"][1]["prediction"]["estimated_price_usd"] == baseline.json()["estimated_price_usd"]
