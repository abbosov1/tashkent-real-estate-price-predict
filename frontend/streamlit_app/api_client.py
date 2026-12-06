"""HTTP client connecting Streamlit frontend to FastAPI backend with graceful error handling."""

from __future__ import annotations

import os
from typing import Any

import httpx


class BackendClientError(RuntimeError):
    """Raised when the FastAPI backend is unreachable or returns an error payload."""

    def __init__(self, message: str, status_code: int | None = None, details: Any = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.details = details


class RealEstateAPIClient:
    """Thin typed HTTPX client for the Tashkent Real Estate FastAPI service."""

    def __init__(self, base_url: str | None = None, timeout: float = 10.0) -> None:
        raw_url = str(base_url or os.getenv("BACKEND_API_URL") or "http://127.0.0.1:8000")
        self.base_url = raw_url.rstrip("/")
        self.timeout = timeout

    def get_health(self) -> dict[str, Any]:
        try:
            with httpx.Client(timeout=3.5) as client:
                resp = client.get(f"{self.base_url}/health")
                resp.raise_for_status()
                return resp.json()
        except Exception as exc:
            return {"status": "unreachable", "model_available": False, "model_version": None, "error": str(exc)}

    def get_districts(self) -> list[str]:
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(f"{self.base_url}/districts")
                resp.raise_for_status()
                return list(resp.json().get("districts", []))
        except Exception as exc:
            raise BackendClientError(f"Could not load districts from backend ({self.base_url}).") from exc

    def get_model_info(self) -> dict[str, Any]:
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(f"{self.base_url}/model/info")
                resp.raise_for_status()
                return resp.json()
        except httpx.HTTPStatusError as exc:
            raise BackendClientError(
                "Model metadata is currently unavailable on the backend.",
                status_code=exc.response.status_code,
            ) from exc
        except Exception as exc:
            raise BackendClientError(
                f"Backend API at {self.base_url} is offline or unreachable."
            ) from exc

    def predict(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(f"{self.base_url}/predict", json=payload)
                if resp.status_code == 422:
                    body = resp.json()
                    details = body.get("details") or body.get("detail")
                    raise BackendClientError(
                        body.get("message", "Invalid property input parameters."),
                        status_code=422,
                        details=details,
                    )
                if resp.status_code == 503:
                    raise BackendClientError(
                        "Prediction model is currently unavailable on the API server.",
                        status_code=503,
                    )
                resp.raise_for_status()
                return resp.json()
        except BackendClientError:
            raise
        except Exception as exc:
            raise BackendClientError(
                f"Unable to reach FastAPI prediction service at {self.base_url}. "
                "Ensure the backend server is running (`uvicorn backend.app.main:app`)."
            ) from exc
