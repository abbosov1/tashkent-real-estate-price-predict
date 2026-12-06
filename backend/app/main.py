"""FastAPI application factory with lifespan model loading and restricted CORS."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import router
from backend.app.config import BackendSettings
from backend.app.core.exceptions import register_exception_handlers
from backend.app.core.logging import configure_logging
from backend.app.services.prediction_service import PredictionService


def create_app(artifacts_dir: Path | None = None) -> FastAPI:
    settings = BackendSettings()
    configure_logging(settings.log_level)
    resolved_artifacts = artifacts_dir if artifacts_dir is not None else settings.artifacts_dir

    @asynccontextmanager
    async def lifespan(app_instance: FastAPI) -> AsyncIterator[None]:
        service = PredictionService(artifacts_dir=resolved_artifacts)
        service.load()
        app_instance.state.prediction_service = service
        yield

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Production-style REST API serving calibrated Tashkent residential property price "
            "predictions in USD & UZS, 80%/90% conformal intervals, reliability tiers, and TreeSHAP drivers."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Accept"],
    )

    register_exception_handlers(application)
    application.include_router(router)
    return application


app = create_app()
