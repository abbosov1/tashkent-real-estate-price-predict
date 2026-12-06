"""Normalization utilities for Tashkent districts, text PII scrubbing, currencies, and categories."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from src.config import TASHKENT_DISTRICTS

# Ordered patterns mapping Russian, Uzbek Latin, Uzbek Cyrillic, and historical names
# to the 12 official administrative districts of Tashkent.
_DISTRICT_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Mirzo Ulugbek", ("мирзо-улугбек", "мирзо улугбек", "м.улугбек", "mirzo ulug", "mirzo-ulug", "mirzoulugbek")),
    ("Chilonzor", ("чиланзар", "чилонзор", "chilonzor", "chilanzar")),
    ("Yunusobod", ("юнусабад", "юнусобод", "yunusobod", "yunusabad")),
    ("Yakkasaroy", ("яккасарай", "яккасарой", "yakkasaroy", "yakkasaray", "yakkasaraj")),
    ("Mirabad", ("мирабад", "миробод", "mirabad", "mirobod")),
    ("Shayxontohur", ("шайхантахур", "шайхонтохур", "шайхантаур", "shayxontohur", "shaykhantakhur", "shajkhantakhur")),
    ("Yashnobod", ("яшнабад", "яшнобод", "хамзин", "yashnobod", "yashnabad")),
    ("Olmazor", ("алмазар", "олмазор", "сабир-рахим", "олмазар", "olmazor", "almazar")),
    ("Uchtepa", ("учтеп", "uchtepa", "акмаль-икрам")),
    ("Sergeli", ("сергели", "sergeli", "sirg'ali", "sirgali")),
    ("Yangihayot", ("янгихаёт", "янгихает", "янгихайот", "yangihayot", "yangikhayot", "yangihayot")),
    ("Bektemir", ("бектемир", "bektemir")),
)

# Regex matching Uzbekistan local/international phone patterns inside free text
_PHONE_REGEX = re.compile(
    r"(?:\+?998[\s\-()]*)?(?:\d[\s\-()]*){8,12}\d"
)


def redact_pii_text(text: str | None) -> str | None:
    """Strip phone numbers and normalize whitespace in free-text descriptions."""
    if text is None:
        return None
    cleaned = _PHONE_REGEX.sub("[REDACTED_PHONE]", str(text))
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned if cleaned else None


def normalize_district(raw_text: str | None) -> str | None:
    """Map raw Russian/Uzbek district strings to canonical 12 Tashkent district names."""
    if not raw_text:
        return None
    lower = raw_text.lower().replace("ʻ", "'").replace("’", "'")
    for canonical, keywords in _DISTRICT_PATTERNS:
        for kw in keywords:
            if kw in lower:
                return canonical
    # Direct exact match fallback
    for canonical in TASHKENT_DISTRICTS:
        if canonical.lower() in lower:
            return canonical
    return None


def normalize_building_type(raw_value: str | None) -> str:
    """Map raw building market labels to 'New building', 'Secondary', or 'Unknown'."""
    if not raw_value:
        return "Unknown"
    low = raw_value.lower()
    if any(k in low for k in ("new", "новострой", "первич", "yangi")):
        return "New building"
    if any(k in low for k in ("second", "вторич", "ikkinchi", "старый фонд")):
        return "Secondary"
    return "Unknown"


def normalize_property_type(raw_value: str | None) -> str:
    """Map raw property category to 'Apartment', 'House', 'Townhouse', or 'Other'."""
    if not raw_value:
        return "Apartment"
    low = raw_value.lower()
    if any(k in low for k in ("таунхаус", "townhouse")):
        return "Townhouse"
    # Check apartment tokens before house tokens so 'newhousesflats' / 'newhouse flat' map to Apartment
    if any(k in low for k in ("квартир", "апартамент", "студи", "комнат", "flat", "apartment", "kvartira")):
        return "Apartment"
    if any(k in low for k in ("дом", "коттедж", "дача", "участ", "cottage", "hovli", "dacha")) or re.search(
        r"\bhouses?\b", low
    ):
        return "House"
    return "Other"


def normalize_condition(raw_value: str | None) -> str:
    """Map renovation condition labels to standardized tiers."""
    if not raw_value:
        return "Unknown"
    low = raw_value.lower()
    if any(k in low for k in ("дизайн", "евро", "современ", "под ключ", "euro", "modern", "свежий")):
        return "Euro / Modern"
    if any(k in low for k in ("косметич", "чистов", "с ремонтом", "есть ремонт", "обычное", "с мебелью", "хорош", "cosmetic")):
        return "Cosmetic / Good"
    if any(k in low for k in ("чернов", "предчистов", "без отделки", "без стен", "коробка", "от строител", "недостроен", "shell", "rough")):
        return "Shell / Rough finish"
    if any(k in low for k in ("требует", "частичн", "без ремонта", "needs")):
        return "Needs renovation"
    return "Unknown"


def normalize_currency_prices(
    price: float | None,
    currency: str | None,
    usd_to_uzs_rate: float,
    explicit_usd: float | None = None,
    explicit_uzs: float | None = None,
) -> tuple[str | None, float | None, float | None]:
    """Normalize original price and currency into consistent USD and UZS values."""
    if usd_to_uzs_rate <= 0:
        raise ValueError(f"Invalid USD->UZS exchange rate: {usd_to_uzs_rate}")

    norm_curr: str | None = None
    if currency:
        c_up = currency.strip().upper()
        if c_up in ("USD", "У.Е.", "УЕ", "UE", "$", "Y.E"):
            norm_curr = "USD"
        elif c_up in ("UZS", "СУМ", "SO'M", "SOM"):
            norm_curr = "UZS"
        else:
            norm_curr = c_up

    if price is None or price <= 0:
        return norm_curr, None, None

    if explicit_usd is not None and explicit_usd > 0 and explicit_uzs is not None and explicit_uzs > 0:
        return norm_curr or "USD", round(float(explicit_usd), 2), round(float(explicit_uzs), 2)

    if norm_curr == "USD":
        p_usd = round(float(price), 2)
        p_uzs = round(float(price) * usd_to_uzs_rate, 2)
        return "USD", p_usd, p_uzs
    if norm_curr == "UZS":
        p_uzs = round(float(price), 2)
        p_usd = round(float(price) / usd_to_uzs_rate, 2)
        return "UZS", p_usd, p_uzs

    return norm_curr, None, None


def compute_source_hash(payload: dict[str, Any]) -> str:
    """Deterministic SHA-256 fingerprint of canonical core fields."""
    stable_subset = {
        "source": payload.get("source"),
        "listing_id": str(payload.get("listing_id")),
        "price_usd": payload.get("price_usd"),
        "area": payload.get("area"),
        "rooms": payload.get("rooms"),
        "district": payload.get("district"),
        "floor": payload.get("floor"),
        "total_floors": payload.get("total_floors"),
    }
    serialized = json.dumps(stable_subset, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()
