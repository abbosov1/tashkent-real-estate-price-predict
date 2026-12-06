"""Sanitized exception handlers ensuring zero filesystem path or stack-trace leakage."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from src.inference.validation import PropertyInputValidationError

logger = logging.getLogger(__name__)


class ModelUnavailableError(RuntimeError):
    """Raised when the serialized model bundle is unavailable."""


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(PropertyInputValidationError)
    async def handle_domain_validation_error(
        request: Request, exc: PropertyInputValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={
                "error": "validation_error",
                "message": "One or more property attributes failed domain validation.",
                "details": exc.errors,
            },
        )

    @app.exception_handler(ModelUnavailableError)
    async def handle_model_unavailable(
        request: Request, exc: ModelUnavailableError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "error": "model_unavailable",
                "message": "Prediction model is not currently loaded.",
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled backend exception on %s", request.url.path)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "internal_server_error",
                "message": "An unexpected error occurred while processing the request.",
            },
        )
