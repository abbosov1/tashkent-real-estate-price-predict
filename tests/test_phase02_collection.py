"""Phase 2 tests: unit and integration tests for the data collection pipeline."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.data_collection.base_collector import AccessRestrictionError, BaseCollector
from src.data_collection.deduplicator import deduplicate_collected_records
from src.data_collection.normalizer import (
    compute_source_hash,
    normalize_building_type,
    normalize_condition,
    normalize_currency_prices,
    normalize_district,
    normalize_property_type,
    redact_pii_text,
)
from src.data_collection.parser import (
    normalize_etagi_record,
    normalize_realt24_record,
    parse_etagi_catalog_html,
    parse_realt24_catalog_html,
    parse_realt24_title_specs,
)
from src.data_collection.validators import validate_collected_record


def test_pii_redaction_strips_phone_numbers() -> None:
    raw = "Срочно продается квартира тел +998 90 123-45-67 или 996166326 звоните!"
    cleaned = redact_pii_text(raw)
    assert cleaned is not None
    assert "123-45-67" not in cleaned
    assert "996166326" not in cleaned
    assert "[REDACTED_PHONE]" in cleaned


def test_district_normalization_variants() -> None:
    assert normalize_district("Ташкент, Юнусабадский район, 11-й квартал") == "Yunusobod"
    assert normalize_district("Чиланзарский р-н") == "Chilonzor"
    assert normalize_district("Мирзо-Улугбекский район") == "Mirzo Ulugbek"
    assert normalize_district("Яккасарайский район, ЖК Solaris") == "Yakkasaroy"
    assert normalize_district("Янгихаётский район") == "Yangihayot"
    assert normalize_district("Хамзинский район") == "Yashnobod"
    assert normalize_district("Сабир-Рахимовский") == "Olmazor"
    assert normalize_district("Самаркандская область") is None


def test_currency_normalization_never_mixes_usd_and_uzs() -> None:
    curr, usd, uzs = normalize_currency_prices(85000, "usd", usd_to_uzs_rate=12000.0)
    assert curr == "USD"
    assert usd == 85000.0
    assert uzs == 1_020_000_000.0

    curr2, usd2, uzs2 = normalize_currency_prices(600_000_000, "UZS", usd_to_uzs_rate=12000.0)
    assert curr2 == "UZS"
    assert usd2 == 50000.0
    assert uzs2 == 600_000_000.0

    # Zero or negative price must return None, never 0
    _, usd_bad, uzs_bad = normalize_currency_prices(0, "USD", usd_to_uzs_rate=12000.0)
    assert usd_bad is None and uzs_bad is None


def test_realt24_title_and_html_parsing_strips_pii() -> None:
    rooms, area, floor, total_floors = parse_realt24_title_specs(
        "3-комнатная квартира − 79.4 м², 5/13 этаж"
    )
    assert (rooms, area, floor, total_floors) == (3, 79.4, 5, 13)

    # Missing floor/total_floors must stay None, never 0
    r2, a2, f2, tf2 = parse_realt24_title_specs("Студия − 31,5 м²")
    assert (r2, a2, f2, tf2) == (1, 31.5, None, None)

    fake_html = (
        '<html><body><script id="__NEXT_DATA__" type="application/json">'
        + json.dumps(
            {
                "props": {
                    "pageProps": {
                        "dehydratedState": {
                            "queries": [
                                {
                                    "queryKey": ["/properties", "addressRouteKey=tashkentcity"],
                                    "state": {
                                        "data": {
                                            "meta": {"totalPages": 3},
                                            "data": [
                                                {
                                                    "id": "9991",
                                                    "name": "2-комнатная квартира − 60 м², 4/9 этаж",
                                                    "currency": "usd",
                                                    "price": {"usd": 72000, "uzs": 870000000},
                                                    "phone": "+998901112233",
                                                    "propertyUser": {"id": "55", "firstName": "Test"},
                                                    "description": "Отличная квартира тел 998901112233",
                                                    "subCategory": {
                                                        "key": "newflatsale",
                                                        "name": "Квартира в новостройке",
                                                    },
                                                    "address": {
                                                        "fullAddress": "Ташкент, Чиланзарский район",
                                                        "geoLocation": {
                                                            "latitude": 41.285,
                                                            "longitude": 69.205,
                                                        },
                                                    },
                                                    "publishedAt": "2026-12-05T10:00:00+00:00",
                                                }
                                            ],
                                        }
                                    },
                                }
                            ]
                        }
                    }
                }
            }
        )
        + "</script></body></html>"
    )

    items, meta = parse_realt24_catalog_html(fake_html, collected_at="2026-12-06T12:00:00+00:00")
    assert len(items) == 1
    assert meta["totalPages"] == 3
    assert "phone" not in items[0]
    assert "propertyUser" not in items[0]
    assert "998901112233" not in (items[0]["description"] or "")

    norm = normalize_realt24_record(items[0], usd_to_uzs_rate=12084.47)
    ok, reasons = validate_collected_record(norm)
    assert ok, f"Unexpected validation failure: {reasons}"
    assert norm["district"] == "Chilonzor"
    assert norm["building_type"] == "New building"
    assert norm["property_type"] == "Apartment"


def test_etagi_ssr_parsing_and_normalization() -> None:
    payload = {
        "lists": {
            "flatsKeepList": [{"value": 7, "label": "Евроремонт"}],
            "flats": [
                {
                    "object_id": 140001,
                    "user_id": 8888,
                    "city_id": 1706,
                    "price": "95000",
                    "square": 74.5,
                    "rooms": 3,
                    "floor": 6,
                    "floors": 9,
                    "newhouses_id": None,
                    "keep": "7",
                    "type_text": "квартиры",
                    "la": "41.311",
                    "lo": "69.279",
                    "meta": {
                        "city": "Ташкент",
                        "district": "Мирабадский",
                        "city_district": "Мирабадский район",
                    },
                }
            ],
        }
    }
    html = f"<html><body><script>var data={json.dumps(payload)};</script></body></html>"
    items = parse_etagi_catalog_html(html, collected_at="2026-12-06T12:00:00+00:00")
    assert len(items) == 1
    assert "user_id" not in items[0]
    norm = normalize_etagi_record(items[0], usd_to_uzs_rate=12084.47)
    ok, reasons = validate_collected_record(norm)
    assert ok, f"Unexpected validation failure: {reasons}"
    assert norm["district"] == "Mirabad"
    assert norm["condition"] == "Euro / Modern"
    assert norm["building_type"] == "Secondary"
    assert norm["published_at"] is None


def test_validator_catches_invalid_floor_and_coordinates_and_deduplicates() -> None:
    bad_rec: dict[str, Any] = {
        "listing_id": "1",
        "source": "etagi",
        "listing_url": "https://tashkent.etagi.com/realty/1/",
        "title": "Test",
        "price": 50000.0,
        "currency": "USD",
        "price_usd": 50000.0,
        "price_uzs": 600_000_000.0,
        "area": 50.0,
        "rooms": 2,
        "district": "Chilonzor",
        "floor": 12,
        "total_floors": 9,  # Invalid: floor > total_floors
        "building_type": "Secondary",
        "property_type": "Apartment",
        "condition": "Unknown",
        "latitude": 55.75,  # Invalid: Moscow latitude, outside Tashkent!
        "longitude": 69.25,
        "published_at": None,
        "collected_at": "2026-12-06T12:00:00+00:00",
        "description": None,
        "source_hash": "abc",
    }
    ok, reasons = validate_collected_record(bad_rec)
    assert not ok
    assert "floor_exceeds_total_floors" in reasons
    assert "latitude_outside_tashkent" in reasons

    good_rec = dict(bad_rec, floor=4, latitude=41.28)
    good_rec["source_hash"] = compute_source_hash(good_rec)
    unique, dups = deduplicate_collected_records([good_rec, dict(good_rec)])
    assert len(unique) == 1
    assert len(dups) == 1


def test_resumable_checkpoint_roundtrip(tmp_path: Path) -> None:
    class DummyCollector(BaseCollector):
        source_name = "dummy"

        def collect(self, max_listings: int = 10, resume: bool = True) -> list[dict[str, Any]]:
            return self.load_existing_raw_records()

    col = DummyCollector(raw_dir=tmp_path)
    col.append_sanitized_raw_records([{"id": "101", "val": 1}])
    col.save_checkpoint({"completed_urls": ["https://example.org/p1"], "seen_ids": ["101"]})

    col_resumed = DummyCollector(raw_dir=tmp_path)
    assert len(col_resumed.collect(resume=True)) == 1
    assert "https://example.org/p1" in col_resumed.load_checkpoint()["completed_urls"]
    assert normalize_building_type("Новостройка") == "New building"
    assert normalize_property_type("Таунхаус") == "Townhouse"
    assert normalize_property_type("квартиры flat newhousesflats") == "Apartment"
    assert normalize_property_type("Дома и коттеджи housesale") == "House"
    assert normalize_condition("Черновая отделка") == "Shell / Rough finish"
    assert AccessRestrictionError is not None


def test_collected_parquet_artifact_and_summary_integrity() -> None:
    import pandas as pd

    from src.config import DATA_REPORTS_DIR, INTERIM_DATA_DIR, TASHKENT_DISTRICTS

    parquet_path = INTERIM_DATA_DIR / "collected_listings.parquet"
    summary_path = DATA_REPORTS_DIR / "collection_summary.json"
    assert parquet_path.is_file(), "collected_listings.parquet must exist"
    assert summary_path.is_file(), "collection_summary.json must exist"

    df = pd.read_parquet(parquet_path)
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert len(df) == summary["valid_records"]
    assert 1000 <= len(df) <= 6000
    assert set(df["district"].unique()) == set(TASHKENT_DISTRICTS)
    assert set(df["source"].unique()) == {"realt24", "etagi"}
    assert "phone" not in df.columns

