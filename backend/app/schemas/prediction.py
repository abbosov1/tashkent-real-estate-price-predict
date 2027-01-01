"""Pydantic v2 request and response contracts for the FastAPI backend."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PropertyPredictionRequest(BaseModel):
    """Input schema for single residential property valuation."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "area": 75.0,
                "rooms": 3,
                "district": "Chilonzor",
                "floor": 4,
                "total_floors": 9,
                "building_type": "New building",
                "property_type": "Apartment",
                "condition": "Euro / Modern",
                "latitude": 41.285,
                "longitude": 69.205,
            }
        },
    )

    area: float = Field(..., description="Total property floor area in square meters (10–1,500 m²).")
    district: str = Field(..., max_length=64, description="Official Tashkent administrative district.")
    rooms: int | None = Field(default=None, description="Number of residential rooms (1–15).")
    floor: int | None = Field(default=None, description="Floor number (1–55).")
    total_floors: int | None = Field(default=None, description="Total building floors (1–55, >= floor).")
    building_type: str = Field(
        default="Unknown",
        max_length=32,
        description="Building market segment: 'New building', 'Secondary', or 'Unknown'.",
    )
    property_type: str = Field(
        default="Apartment",
        max_length=32,
        description="Property category: Apartment is currently valuated. House and Townhouse requests abstain (422).",
    )
    condition: str = Field(
        default="Unknown",
        max_length=40,
        description="Renovation tier: 'Euro / Modern', 'Cosmetic / Good', 'Shell / Rough finish', 'Needs renovation', or 'Unknown'.",
    )
    latitude: float | None = Field(default=None, description="Optional WGS84 latitude inside Tashkent.")
    longitude: float | None = Field(default=None, description="Optional WGS84 longitude inside Tashkent.")

    # Lax Pydantic coercion would turn JSON true/false into integers before
    # canonical inference validation, unlike raw batch records.
    @field_validator("area", "rooms", "floor", "total_floors", "latitude", "longitude", mode="before")
    @classmethod
    def reject_boolean_numbers(cls, value: Any) -> Any:
        if isinstance(value, bool):
            raise ValueError("Boolean is not a valid numeric property attribute.")
        return value


class BatchPredictionRequest(BaseModel):
    """Batch request accepting raw dicts so per-item domain validation errors are returned cleanly."""

    model_config = ConfigDict(extra="forbid")
    records: list[dict[str, Any]] = Field(..., min_length=1, max_length=100)


class HealthResponse(BaseModel):
    status: str
    model_available: bool
    model_version: str | None


class DistrictsResponse(BaseModel):
    count: int
    districts: list[str]


class IntervalBounds(BaseModel):
    lower: float
    upper: float
    lower_uzs: float
    upper_uzs: float


class ReliabilityInfo(BaseModel):
    reliability_level: str
    district_training_count: int
    knn_feature_distance: float
    imputed_fields: list[str]
    explanation: str


class InfluencingFactor(BaseModel):
    feature: str
    feature_value: Any
    direction: str
    approx_price_effect_pct: float
    shap_log_value: float


class PredictionResponse(BaseModel):
    estimated_price_usd: float
    estimated_price_uzs: float
    price_per_sqm_usd: float
    price_per_sqm_uzs: float
    exchange_rate: dict[str, Any]
    prediction_interval_80_usd: IntervalBounds
    prediction_interval_90_usd: IntervalBounds
    reliability: ReliabilityInfo
    top_influencing_factors: list[InfluencingFactor]
    property_summary: dict[str, Any]
    model_version: str
    model_name: str


class BatchItemResult(BaseModel):
    index: int
    status: str
    prediction: PredictionResponse | None = None
    errors: list[dict[str, str]] | None = None


class BatchPredictionResponse(BaseModel):
    total: int
    succeeded: int
    failed: int
    results: list[BatchItemResult]


class ModelInfoResponse(BaseModel):
    model_type: str
    model_name: str
    model_version: str
    training_date: str
    dataset_version: str
    supported_districts: list[str]
    supported_features: list[str]
    supported_building_types: list[str]
    supported_property_types: list[str]
    supported_conditions: list[str]
    exchange_rate: dict[str, Any]
    evaluation_metadata: dict[str, Any]
