"""Official Central Bank of Uzbekistan (CBU) USD/UZS exchange rate provider."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.config import EXTERNAL_DATA_DIR

logger = logging.getLogger(__name__)

CBU_USD_ENDPOINT = "https://cbu.uz/ru/arkhiv-kursov-valyut/json/USD/"
DEFAULT_CACHE_PATH = EXTERNAL_DATA_DIR / "cbu_usd_uzs_rate.json"


@dataclass(frozen=True)
class ExchangeRateRecord:
    """Traceable exchange rate snapshot."""

    base_currency: str
    quote_currency: str
    rate: float
    official_date: str
    source_url: str
    fetched_at: str


def fetch_cbu_usd_uzs_rate(
    cache_path: Path = DEFAULT_CACHE_PATH,
    force_refresh: bool = False,
    fallback_rate: float = 12084.47,
) -> ExchangeRateRecord:
    """Fetch official USD->UZS exchange rate from CBU or load cached snapshot."""
    if cache_path.is_file() and not force_refresh:
        payload = json.loads(cache_path.read_text(encoding="utf-8"))
        return ExchangeRateRecord(**payload)

    session = requests.Session()
    session.mount(
        "https://",
        HTTPAdapter(max_retries=Retry(total=3, backoff_factor=1.0, status_forcelist=[500, 502, 503, 504])),
    )
    fetched_at = datetime.now(UTC).isoformat()
    try:
        resp = session.get(CBU_USD_ENDPOINT, timeout=12)
        resp.raise_for_status()
        items = resp.json()
        if isinstance(items, list) and items:
            entry = items[0]
            rate_val = float(entry["Rate"])
            official_date = str(entry.get("Date", "unknown"))
            record = ExchangeRateRecord(
                base_currency="USD",
                quote_currency="UZS",
                rate=rate_val,
                official_date=official_date,
                source_url=CBU_USD_ENDPOINT,
                fetched_at=fetched_at,
            )
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(json.dumps(asdict(record), indent=2), encoding="utf-8")
            logger.info("Fetched official CBU USD/UZS rate: %.2f (date=%s)", rate_val, official_date)
            return record
    except Exception as exc:
        logger.warning("CBU rate live fetch failed (%s); falling back to documented snapshot %.2f", exc, fallback_rate)

    record = ExchangeRateRecord(
        base_currency="USD",
        quote_currency="UZS",
        rate=fallback_rate,
        official_date="05.12.2026",
        source_url=CBU_USD_ENDPOINT + " (fallback)",
        fetched_at=fetched_at,
    )
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(asdict(record), indent=2), encoding="utf-8")
    return record
