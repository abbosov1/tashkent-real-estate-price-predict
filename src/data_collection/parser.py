"""SSR HTML parsers and record normalizers for Realt24.uz and Tashkent Etagi."""

from __future__ import annotations

import json
import re
from typing import Any

from bs4 import BeautifulSoup

from src.data_collection.normalizer import (
    compute_source_hash,
    normalize_building_type,
    normalize_condition,
    normalize_currency_prices,
    normalize_district,
    normalize_property_type,
    redact_pii_text,
)

_REALT24_PII_KEYS = frozenset(
    {"phone", "propertyUser", "user", "owner", "author", "contacts", "agent", "imageSets", "layoutImageSets"}
)
_ETAGI_PII_KEYS = frozenset(
    {"user_id", "realtor_id", "phone", "fio", "agent", "visual", "main_photo", "media"}
)

_ROOMS_RE = re.compile(r"(\d+)\s*[-–]?\s*комнат", re.IGNORECASE)
_AREA_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:м²|м2|кв\.?\s*м)", re.IGNORECASE)
_FLOOR_PAIR_RE = re.compile(r"(-?\d+)\s*/\s*(\d+)\s*этаж", re.IGNORECASE)
_SINGLE_FLOORS_RE = re.compile(r"(\d+)\s*[-–]?\s*этажн", re.IGNORECASE)


def _as_dict(val: Any) -> dict[str, Any]:
    return val if isinstance(val, dict) else {}


def _safe_float(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        num = float(str(val).replace(",", ".").strip())
        return num if num == num else None  # NaN check
    except (ValueError, TypeError):
        return None


def _safe_int(val: Any) -> int | None:
    if val is None or val == "":
        return None
    try:
        return int(float(str(val).strip()))
    except (ValueError, TypeError):
        return None


# ---------------------------------------------------------------------------
# Realt24.uz SSR Parsing & Normalization
# ---------------------------------------------------------------------------


def parse_realt24_catalog_html(html: str, collected_at: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Extract PII-scrubbed raw listing dicts and pagination metadata from Realt24 SSR HTML."""
    soup = BeautifulSoup(html, "lxml")
    script = soup.find("script", id="__NEXT_DATA__")
    if script is None or not script.string:
        return [], {}

    payload = json.loads(script.string)
    queries = (
        payload.get("props", {})
        .get("pageProps", {})
        .get("dehydratedState", {})
        .get("queries", [])
    )

    for query in queries:
        qkey = str(query.get("queryKey", ""))
        if "addressRouteKey=tashkentcity" not in qkey:
            continue
        state_data = query.get("state", {}).get("data", {})
        if not isinstance(state_data, dict):
            continue
        raw_items = state_data.get("data", [])
        meta = state_data.get("meta", {})
        if not isinstance(raw_items, list):
            continue

        sanitized_items: list[dict[str, Any]] = []
        for item in raw_items:
            if not isinstance(item, dict):
                continue
            clean_item = {k: v for k, v in item.items() if k not in _REALT24_PII_KEYS}
            clean_item["description"] = redact_pii_text(clean_item.get("description"))
            clean_item["_source"] = "realt24"
            clean_item["_collected_at"] = collected_at
            sanitized_items.append(clean_item)
        return sanitized_items, meta if isinstance(meta, dict) else {}

    return [], {}


def parse_realt24_title_specs(title: str | None) -> tuple[int | None, float | None, int | None, int | None]:
    """Extract (rooms, area_sqm, floor, total_floors) from Realt24 structured title."""
    if not title:
        return None, None, None, None

    rooms: int | None = None
    m_rooms = _ROOMS_RE.search(title)
    if m_rooms:
        rooms = int(m_rooms.group(1))
    elif "студи" in title.lower():
        rooms = 1

    area: float | None = None
    m_area = _AREA_RE.search(title)
    if m_area:
        area = _safe_float(m_area.group(1))

    floor: int | None = None
    total_floors: int | None = None
    m_fl = _FLOOR_PAIR_RE.search(title)
    if m_fl:
        floor = int(m_fl.group(1))
        total_floors = int(m_fl.group(2))
    else:
        m_sf = _SINGLE_FLOORS_RE.search(title)
        if m_sf:
            total_floors = int(m_sf.group(1))

    return rooms, area, floor, total_floors


def normalize_realt24_record(raw: dict[str, Any], usd_to_uzs_rate: float) -> dict[str, Any]:
    """Normalize a PII-sanitized Realt24 raw item into the unified 22-field schema."""
    listing_id = str(raw.get("id") or "").strip()
    title = (raw.get("name") or raw.get("secondaryName") or "").strip() or None
    description = redact_pii_text(raw.get("description"))

    rooms, area, floor, total_floors = parse_realt24_title_specs(title)
    if rooms is None and description:
        m_r = _ROOMS_RE.search(description)
        if m_r:
            rooms = int(m_r.group(1))
    if area is None and description:
        m_a = _AREA_RE.search(description)
        if m_a:
            area = _safe_float(m_a.group(1))

    price_obj = _as_dict(raw.get("price"))
    orig_curr = str(raw.get("currency") or "usd").upper()
    orig_price = _safe_float(price_obj.get("usd") if orig_curr == "USD" else price_obj.get("uzs"))
    if orig_price is None:
        orig_price = _safe_float(price_obj.get("usd"))
        orig_curr = "USD"

    norm_curr, price_usd, _ = normalize_currency_prices(
        price=orig_price,
        currency=orig_curr,
        usd_to_uzs_rate=usd_to_uzs_rate,
    )
    price_uzs = round(price_usd * usd_to_uzs_rate, 2) if price_usd is not None else None

    subcat = _as_dict(raw.get("subCategory"))
    subcat_text = f"{subcat.get('key', '')} {subcat.get('name', '')} {title or ''}"
    property_type = normalize_property_type(subcat_text)
    building_type = normalize_building_type(subcat_text)
    condition = normalize_condition(f"{title or ''} {description or ''}")

    addr = _as_dict(raw.get("address"))
    full_addr = str(addr.get("fullAddress") or addr.get("area") or "")
    district = normalize_district(full_addr)

    geo = _as_dict(addr.get("geoLocation"))
    lat = _safe_float(geo.get("latitude"))
    lon = _safe_float(geo.get("longitude"))

    record: dict[str, Any] = {
        "listing_id": listing_id,
        "source": "realt24",
        "listing_url": f"https://realt24.uz/ru/listing/{listing_id}/" if listing_id else "",
        "title": title,
        "price": orig_price,
        "currency": norm_curr,
        "price_usd": price_usd,
        "price_uzs": price_uzs,
        "area": area,
        "rooms": rooms,
        "district": district,
        "floor": floor,
        "total_floors": total_floors,
        "building_type": building_type,
        "property_type": property_type,
        "condition": condition,
        "latitude": lat,
        "longitude": lon,
        "published_at": raw.get("publishedAt") or raw.get("createdAt") or None,
        "collected_at": raw.get("_collected_at"),
        "description": description,
    }
    record["source_hash"] = compute_source_hash(record)
    return record


# ---------------------------------------------------------------------------
# Tashkent Etagi SSR Parsing & Normalization
# ---------------------------------------------------------------------------


def parse_etagi_catalog_html(
    html: str,
    collected_at: str,
    route_prefix: str = "/realty/",
) -> list[dict[str, Any]]:
    """Extract PII-scrubbed raw listing dicts from Tashkent Etagi SSR HTML (`var data=...`)."""
    soup = BeautifulSoup(html, "lxml")
    data_obj: dict[str, Any] | None = None

    for sc in soup.find_all("script"):
        txt = (sc.string or "").strip()
        if txt.startswith("var data="):
            json_str = txt[len("var data=") :].rstrip(";").strip()
            try:
                data_obj = json.loads(json_str)
            except json.JSONDecodeError:
                continue
            break

    if not isinstance(data_obj, dict):
        return []

    lists_dict = data_obj.get("lists")
    if not isinstance(lists_dict, dict):
        return []

    keep_map: dict[str, str] = {}
    for keep_list_key in ("flatsKeepList", "cottagesKeepList"):
        for entry in lists_dict.get(keep_list_key) or []:
            if isinstance(entry, dict) and "value" in entry and "label" in entry:
                keep_map[str(entry["value"])] = str(entry["label"])

    raw_list: list[Any] = []
    for list_key in ("flats", "cottages", "nh_flats"):
        candidate = lists_dict.get(list_key)
        if isinstance(candidate, list) and candidate:
            raw_list = candidate
            break

    sanitized: list[dict[str, Any]] = []
    for item in raw_list:
        if not isinstance(item, dict) or not item.get("object_id"):
            continue
        clean = {k: v for k, v in item.items() if k not in _ETAGI_PII_KEYS}
        keep_code = clean.get("keep")
        clean["_keep_label"] = keep_map.get(str(keep_code)) if keep_code is not None else None
        clean["_route_prefix"] = route_prefix
        clean["_source"] = "etagi"
        clean["_collected_at"] = collected_at
        sanitized.append(clean)

    return sanitized


def normalize_etagi_record(raw: dict[str, Any], usd_to_uzs_rate: float) -> dict[str, Any]:
    """Normalize a PII-sanitized Tashkent Etagi raw item into the unified 22-field schema."""
    listing_id = str(raw.get("object_id") or "").strip()
    route_prefix = str(raw.get("_route_prefix") or "/realty/")

    meta = _as_dict(raw.get("meta"))
    city_name = str(meta.get("city") or "")
    city_id = _safe_int(raw.get("city_id"))

    district_raw = f"{meta.get('district') or ''} {meta.get('city_district') or ''} {raw.get('districttr') or ''}"
    district = normalize_district(district_raw)
    # Reject listings outside Tashkent city even if a street/mahalla shares a district name
    if city_id is not None and city_id != 1706 and "ташкент" not in city_name.lower():
        district = None

    price_val = _safe_float(raw.get("price"))
    # Tashkent Etagi activeCurrency is 'UE' (USD equivalent)
    norm_curr, price_usd, price_uzs = normalize_currency_prices(
        price=price_val,
        currency="USD",
        usd_to_uzs_rate=usd_to_uzs_rate,
    )

    area = _safe_float(raw.get("square") or raw.get("area_house"))
    rooms_raw = _safe_int(raw.get("rooms"))
    if (rooms_raw is None or rooms_raw <= 0) and raw.get("studio") is True:
        rooms = 1
    elif rooms_raw is not None and rooms_raw >= 1:
        rooms = rooms_raw
    else:
        rooms = None

    floor = _safe_int(raw.get("floor"))
    total_floors = _safe_int(raw.get("floors"))

    prop_raw = f"{raw.get('type_text') or ''} {raw.get('type') or ''} {raw.get('class') or ''}"
    if route_prefix == "/realty_out/" and "квартир" not in prop_raw.lower():
        property_type = "House"
    else:
        property_type = normalize_property_type(prop_raw)

    newhouses_id = _safe_int(raw.get("newhouses_id"))
    if newhouses_id is not None and newhouses_id > 0:
        building_type = "New building"
    elif property_type == "Apartment":
        building_type = "Secondary"
    else:
        building_type = "Unknown"

    condition = normalize_condition(raw.get("_keep_label"))

    lat = _safe_float(raw.get("la"))
    lon = _safe_float(raw.get("lo"))

    complex_part = f", ЖК {meta['newcomplex']}" if meta.get("newcomplex") else ""
    rooms_part = f"{rooms}-комн." if rooms else "Объект"
    area_part = f" {area} м²" if area else ""
    title = f"{rooms_part} {property_type.lower()}{area_part}{complex_part}".strip()

    record: dict[str, Any] = {
        "listing_id": listing_id,
        "source": "etagi",
        "listing_url": f"https://tashkent.etagi.com{route_prefix}{listing_id}/" if listing_id else "",
        "title": title,
        "price": price_val,
        "currency": norm_curr,
        "price_usd": price_usd,
        "price_uzs": price_uzs,
        "area": area,
        "rooms": rooms,
        "district": district,
        "floor": floor,
        "total_floors": total_floors,
        "building_type": building_type,
        "property_type": property_type,
        "condition": condition,
        "latitude": lat,
        "longitude": lon,
        "published_at": None,
        "collected_at": raw.get("_collected_at"),
        "description": redact_pii_text(meta.get("city_district")),
    }
    record["source_hash"] = compute_source_hash(record)
    return record
