"""Record-level schema and domain validators for collected property listings."""

from __future__ import annotations

from typing import Any

from src.config import TASHKENT_DISTRICTS, TASHKENT_LAT_BOUNDS, TASHKENT_LON_BOUNDS

REQUIRED_SCHEMA_FIELDS: tuple[str, ...] = (
    "listing_id",
    "source",
    "listing_url",
    "title",
    "price",
    "currency",
    "price_usd",
    "price_uzs",
    "area",
    "rooms",
    "district",
    "floor",
    "total_floors",
    "building_type",
    "property_type",
    "condition",
    "latitude",
    "longitude",
    "published_at",
    "collected_at",
    "description",
    "source_hash",
)


def validate_collected_record(record: dict[str, Any]) -> tuple[bool, list[str]]:
    """Validate a normalized collected listing record without mutating missing values into zeros."""
    reasons: list[str] = []

    for key in REQUIRED_SCHEMA_FIELDS:
        if key not in record:
            reasons.append(f"missing_schema_key:{key}")

    if not record.get("listing_id"):
        reasons.append("empty_listing_id")
    if not record.get("source"):
        reasons.append("empty_source")
    url = str(record.get("listing_url") or "")
    if not url.startswith("https://"):
        reasons.append("invalid_listing_url")

    price_usd = record.get("price_usd")
    if price_usd is None or not isinstance(price_usd, (int, float)) or price_usd <= 0:
        reasons.append("missing_or_nonpositive_price_usd")
    elif price_usd < 3000 or price_usd > 10_000_000:
        reasons.append("implausible_collection_price_usd")

    area = record.get("area")
    if area is None or not isinstance(area, (int, float)) or area <= 0:
        reasons.append("missing_or_nonpositive_area")
    elif area < 8.0 or area > 3000.0:
        reasons.append("implausible_collection_area")

    district = record.get("district")
    if district is None or district not in TASHKENT_DISTRICTS:
        reasons.append("non_tashkent_or_missing_district")

    rooms = record.get("rooms")
    if rooms is not None:
        if not isinstance(rooms, int) or rooms < 1 or rooms > 25:
            reasons.append("invalid_rooms")

    floor = record.get("floor")
    total_floors = record.get("total_floors")
    if floor is not None and (not isinstance(floor, int) or floor < -1 or floor > 60):
        reasons.append("invalid_floor")
    if total_floors is not None and (not isinstance(total_floors, int) or total_floors < 1 or total_floors > 60):
        reasons.append("invalid_total_floors")
    if floor is not None and total_floors is not None and floor > total_floors:
        reasons.append("floor_exceeds_total_floors")

    lat = record.get("latitude")
    lon = record.get("longitude")
    if (lat is None) != (lon is None):
        reasons.append("partial_coordinates")
    elif lat is not None and lon is not None:
        if not (TASHKENT_LAT_BOUNDS[0] <= float(lat) <= TASHKENT_LAT_BOUNDS[1]):
            reasons.append("latitude_outside_tashkent")
        if not (TASHKENT_LON_BOUNDS[0] <= float(lon) <= TASHKENT_LON_BOUNDS[1]):
            reasons.append("longitude_outside_tashkent")

    if record.get("property_type") not in ("Apartment", "House", "Townhouse"):
        reasons.append("non_residential_property_type")

    return (len(reasons) == 0), reasons
