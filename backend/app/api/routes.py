"""FastAPI route definitions for Tashkent Real Estate Price Prediction."""

from __future__ import annotations

from fastapi import APIRouter, Request

from backend.app.schemas.prediction import (
    BatchPredictionRequest,
    BatchPredictionResponse,
    DistrictsResponse,
    HealthResponse,
    ModelInfoResponse,
    PredictionResponse,
    PropertyPredictionRequest,
)
from backend.app.services.prediction_service import PredictionService

router = APIRouter()


def _get_service(request: Request) -> PredictionService:
    svc: PredictionService = request.app.state.prediction_service
    return svc


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(request: Request) -> HealthResponse:
    svc = _get_service(request)
    return HealthResponse(
        status="ok" if svc.is_available else "degraded",
        model_available=svc.is_available,
        model_version=svc.model_version,
    )


@router.get("/districts", response_model=DistrictsResponse, tags=["Metadata"])
def list_districts(request: Request) -> DistrictsResponse:
    svc = _get_service(request)
    districts = svc.get_supported_districts()
    return DistrictsResponse(count=len(districts), districts=districts)


@router.get("/model/info", response_model=ModelInfoResponse, tags=["Metadata"])
def model_info(request: Request) -> ModelInfoResponse:
    svc = _get_service(request)
    return ModelInfoResponse(**svc.get_model_info())


@router.post("/predict", response_model=PredictionResponse, tags=["Prediction"])
def predict_property(
    body: PropertyPredictionRequest,
    request: Request,
) -> PredictionResponse:
    svc = _get_service(request)
    res = svc.predict_single(body.model_dump())
    return PredictionResponse(**res)


@router.post("/predict/batch", response_model=BatchPredictionResponse, tags=["Prediction"])
def predict_batch(
    body: BatchPredictionRequest,
    request: Request,
) -> BatchPredictionResponse:
    svc = _get_service(request)
    res = svc.predict_batch(body.records)
    return BatchPredictionResponse(**res)
