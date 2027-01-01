"""Strict input validation for Tashkent real estate inference payloads."""

from __future__ import annotations

import math
from typing import Any

from src.config import TASHKENT_DISTRICTS, TASHKENT_LAT_BOUNDS, TASHKENT_LON_BOUNDS
from src.data.dataset_builder import MODEL_FEATURES

ALLOWED_BUILDING_TYPES: frozenset[str] = frozenset({"New building", "Secondary", "Unknown"})
ALLOWED_PROPERTY_TYPES: frozenset[str] = frozenset({"Apartment", "House", "Townhouse"})
ALLOWED_CONDITIONS: frozenset[str] = frozenset(
    {
        "Euro / Modern",
        "Cosmetic / Good",
        "Shell / Rough finish",
        "Needs renovation",
        "Unknown",
    }
)


class PropertyInputValidationError(ValueError):
    """Raised when one or more property input fields fail domain validation."""

    def __init__(self, errors: list[dict[str, str]]) -> None:
        self.errors = errors
        msg = "; ".join(f"{e['field']}: {e['message']}" for e in errors)
        super().__init__(msg)


def _parse_strict_int(val: Any, field: str, errors: list[dict[str, str]]) -> int | None:
    if val is None or val == "":
        return None
    if isinstance(val, bool):
        errors.append({"field": field, "message": "Boolean is not a valid integer."})
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, float):
        if math.isnan(val) or math.isinf(val) or not val.is_integer():
            errors.append({"field": field, "message": "Must be a whole integer."})
            return None
        return int(val)
    if isinstance(val, str):
        s = val.strip()
        if not s:
            return None
        try:
            f = float(s)
            if not f.is_integer():
                errors.append({"field": field, "message": "Must be a whole integer."})
                return None
            return int(f)
        except ValueError:
            errors.append({"field": field, "message": "Must be an integer."})
            return None
    errors.append({"field": field, "message": "Unsupported data type for integer field."})
    return None


def _parse_strict_float(val: Any, field: str, errors: list[dict[str, str]]) -> float | None:
    if val is None or val == "":
        return None
    if isinstance(val, bool):
        errors.append({"field": field, "message": "Boolean is not a valid number."})
        return None
    try:
        num = float(val)
    except (ValueError, TypeError, OverflowError):
        errors.append({"field": field, "message": "Must be a finite numeric value."})
        return None
    if math.isnan(num) or math.isinf(num):
        errors.append({"field": field, "message": "NaN and Infinity are not allowed."})
        return None
    return num


def validate_property_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate and canonicalize a single property input dictionary."""
    if not isinstance(payload, dict):
        raise PropertyInputValidationError([{"field": "payload", "message": "Input must be a JSON object."}])

    # A batch record reaches here without Pydantic's single-route extra="forbid".
    # Reject a misspelled or unexpected field instead of silently imputing it.
    # Do not echo the unrecognized field name or its value.
    if any(field not in MODEL_FEATURES for field in payload):
        raise PropertyInputValidationError(
            [{"field": "payload", "message": "Unexpected property attributes are not allowed."}]
        )

    errors: list[dict[str, str]] = []

    # 1. Area (required)
    area = _parse_strict_float(payload.get("area"), "area", errors)
    if area is None and not any(e["field"] == "area" for e in errors):
        errors.append({"field": "area", "message": "Property area (m²) is required."})
    elif area is not None:
        if area < 10.0 or area > 1500.0:
            errors.append(
                {"field": "area", "message": f"Area must be between 10 and 1,500 m² (got {area})."}
            )

    # 2. District (required, strict membership in 12 Tashkent districts)
    raw_district = payload.get("district")
    district: str | None = None
    if raw_district is None or not str(raw_district).strip():
        errors.append({"field": "district", "message": "Tashkent district is required."})
    else:
        d_clean = str(raw_district).strip()
        matched = next((d for d in TASHKENT_DISTRICTS if d.lower() == d_clean.lower()), None)
        if matched is None:
            errors.append(
                {
                    "field": "district",
                    "message": f"Unsupported district '{d_clean}'. Supported: {', '.join(TASHKENT_DISTRICTS)}.",
                }
            )
        else:
            district = matched

    # 3. Rooms (optional for House, recommended/validated when present)
    rooms = _parse_strict_int(payload.get("rooms"), "rooms", errors)
    if rooms is not None:
        if rooms < 1 or rooms > 15:
            errors.append({"field": "rooms", "message": f"Rooms must be between 1 and 15 (got {rooms})."})
        elif area is not None and (area / rooms) < 6.0:
            errors.append(
                {
                    "field": "rooms",
                    "message": f"Area ({area} m²) is physically incompatible with {rooms} rooms (< 6 m²/room).",
                }
            )

    # 4. Floor & Total Floors
    floor = _parse_strict_int(payload.get("floor"), "floor", errors)
    total_floors = _parse_strict_int(payload.get("total_floors"), "total_floors", errors)

    if floor is not None and (floor < 1 or floor > 55):
        errors.append({"field": "floor", "message": f"Floor must be between 1 and 55 (got {floor})."})
    if total_floors is not None and (total_floors < 1 or total_floors > 55):
        errors.append(
            {"field": "total_floors", "message": f"Total floors must be between 1 and 55 (got {total_floors})."}
        )
    if floor is not None and total_floors is not None and floor > total_floors:
        errors.append(
            {
                "field": "floor",
                "message": f"Floor ({floor}) cannot exceed total building floors ({total_floors}).",
            }
        )

    # 5. Categorical enums with clean defaults for optional inputs
    btype = str(payload.get("building_type") or "Unknown").strip()
    matched_bt = next((b for b in ALLOWED_BUILDING_TYPES if b.lower() == btype.lower()), None)
    if matched_bt is None:
        errors.append(
            {
                "field": "building_type",
                "message": f"Unsupported building_type '{btype}'. Allowed: {sorted(ALLOWED_BUILDING_TYPES)}.",
            }
        )

    ptype = str(payload.get("property_type") or "Apartment").strip()
    matched_pt = next((p for p in ALLOWED_PROPERTY_TYPES if p.lower() == ptype.lower()), None)
    if matched_pt is None:
        errors.append(
            {
                "field": "property_type",
                "message": f"Unsupported property_type '{ptype}'. Allowed: {sorted(ALLOWED_PROPERTY_TYPES)}.",
            }
        )

    cond = str(payload.get("condition") or "Unknown").strip()
    matched_cond = next((c for c in ALLOWED_CONDITIONS if c.lower() == cond.lower()), None)
    if matched_cond is None:
        errors.append(
            {
                "field": "condition",
                "message": f"Unsupported condition '{cond}'. Allowed: {sorted(ALLOWED_CONDITIONS)}.",
            }
        )

    # 6. Coordinates (optional, must be paired and inside Tashkent bounds)
    lat = _parse_strict_float(payload.get("latitude"), "latitude", errors)
    lon = _parse_strict_float(payload.get("longitude"), "longitude", errors)
    if (lat is None) != (lon is None):
        errors.append(
            {
                "field": "coordinates",
                "message": "Both latitude and longitude must be provided together, or both omitted.",
            }
        )
    elif lat is not None and lon is not None:
        if not (TASHKENT_LAT_BOUNDS[0] <= lat <= TASHKENT_LAT_BOUNDS[1]):
            errors.append(
                {
                    "field": "latitude",
                    "message": f"Latitude {lat} is outside Tashkent bounds {TASHKENT_LAT_BOUNDS}.",
                }
            )
        if not (TASHKENT_LON_BOUNDS[0] <= lon <= TASHKENT_LON_BOUNDS[1]):
            errors.append(
                {
                    "field": "longitude",
                    "message": f"Longitude {lon} is outside Tashkent bounds {TASHKENT_LON_BOUNDS}.",
                }
            )

    if errors:
        raise PropertyInputValidationError(errors)

    return {
        "area": float(area),  # type: ignore[arg-type]
        "rooms": rooms,
        "district": str(district),
        "floor": floor,
        "total_floors": total_floors,
        "building_type": str(matched_bt),
        "property_type": str(matched_pt),
        "condition": str(matched_cond),
        "latitude": lat,
        "longitude": lon,
    }
