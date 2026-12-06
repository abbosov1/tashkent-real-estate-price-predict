"""Phase 3 tests: verify data cleaning, duplicate/group clustering, and luxury outlier preservation."""

from __future__ import annotations

import pandas as pd

from src.data.cleaner import clean_and_audit_listings, haversine_meters


def _sample_listing(
    listing_id: str,
    source: str = "realt24",
    price: float = 80000.0,
    currency: str = "USD",
    area: float = 72.0,
    rooms: int | None = 3,
    district: str = "Chilonzor",
    floor: int | None = 4,
    total_floors: int | None = 9,
    lat: float | None = 41.2850,
    lon: float | None = 69.2050,
    desc: str | None = "Продается светлая квартира в отличном районе Ташкента.",
) -> dict:
    rate = 12000.0
    p_usd = price if currency == "USD" else round(price / rate, 2)
    p_uzs = round(price * rate, 2) if currency == "USD" else price
    return {
        "listing_id": listing_id,
        "source": source,
        "listing_url": f"https://example.org/{source}/{listing_id}",
        "title": f"{rooms}-комн {area} м²",
        "price": price,
        "currency": currency,
        "price_usd": p_usd,
        "price_uzs": p_uzs,
        "area": area,
        "rooms": rooms,
        "district": district,
        "floor": floor,
        "total_floors": total_floors,
        "building_type": "New building",
        "property_type": "Apartment",
        "condition": "Euro / Modern",
        "latitude": lat,
        "longitude": lon,
        "published_at": "2026-12-05T10:00:00+00:00",
        "collected_at": "2026-12-06T12:00:00+00:00",
        "description": desc,
        "source_hash": f"hash_{source}_{listing_id}",
    }


def test_haversine_distance_sanity() -> None:
    d_zero = haversine_meters(41.30, 69.25, 41.30, 69.25)
    assert d_zero == 0.0
    d_nearby = haversine_meters(41.3000, 69.2500, 41.3003, 69.2500)
    assert 30.0 < d_nearby < 38.0


def test_cross_source_identical_removed_but_distinct_complex_units_kept_and_grouped() -> None:
    rows = [
        # Listing A on realt24
        _sample_listing("101", source="realt24", price=80000, area=72.0, floor=4, lat=41.2850, lon=69.2050),
        # Exact cross-source duplicate on etagi (10m away, 0.2 m² diff, 0.6% price diff) -> DROPPED
        _sample_listing("201", source="etagi", price=80400, area=72.2, floor=4, lat=41.28505, lon=69.20505),
        # Relisted same unit at 6% higher asking price (40m away, same floor & rooms) -> KEPT, SAME property_group_id!
        _sample_listing("102", source="realt24", price=85000, area=72.5, floor=4, lat=41.2852, lon=69.2051),
        # Distinct apartment on a DIFFERENT floor in the same building -> KEPT, DIFFERENT property_group_id!
        _sample_listing(
            "103",
            source="realt24",
            price=81000,
            area=72.0,
            floor=7,
            lat=41.2850,
            lon=69.2050,
            desc="Другая квартира на седьмом этаже с панорамным видом.",
        ),
        # Legitimate luxury apartment ($620,000 for 240 m² = $2,583/m²) -> KEPT!
        _sample_listing(
            "104",
            source="etagi",
            price=620000,
            area=240.0,
            rooms=5,
            district="Mirabad",
            floor=8,
            total_floors=12,
            lat=41.300,
            lon=69.275,
        ),
        # Misclassified monthly rental ($600 for 60 m² = $10/m²) -> REJECTED!
        _sample_listing("901", source="realt24", price=600, area=60.0, floor=2),
        # Inverted floor (floor 11 > total_floors 9) -> REJECTED!
        _sample_listing("902", source="etagi", price=70000, area=65.0, floor=11, total_floors=9),
    ]
    df_in = pd.DataFrame(rows)
    cleaned, rejected, audit = clean_and_audit_listings(df_in, usd_to_uzs_rate=12000.0)

    kept_ids = set(cleaned["listing_id"].tolist())
    assert kept_ids == {"101", "102", "103", "104"}
    assert len(rejected) == 3

    # Verify relisted unit 101 & 102 share property_group_id while 7th-floor unit 103 is separate
    gid_map = dict(zip(cleaned["listing_id"], cleaned["property_group_id"], strict=True))
    assert gid_map["101"] == gid_map["102"]
    assert gid_map["101"] != gid_map["103"]
    assert audit["duplicate_audit"]["cross_source_identical"] == 1


def test_cleaned_dataset_and_audit_reports_exist_and_pass_schema() -> None:
    import json

    from src.config import DATA_REPORTS_DIR, INTERIM_DATA_DIR, REPORTS_DIR, TASHKENT_DISTRICTS

    cleaned_path = INTERIM_DATA_DIR / "cleaned_listings.parquet"
    rejected_path = INTERIM_DATA_DIR / "cleaning_rejected_listings.parquet"
    audit_json = DATA_REPORTS_DIR / "data_quality_audit.json"
    audit_md = REPORTS_DIR / "data_quality_report.md"

    assert cleaned_path.is_file()
    assert rejected_path.is_file()
    assert audit_json.is_file()
    assert audit_md.is_file()

    df = pd.read_parquet(cleaned_path)
    audit = json.loads(audit_json.read_text(encoding="utf-8"))
    assert len(df) == audit["after_cleaning"]["row_count"]
    assert len(df) >= 1500
    assert "property_group_id" in df.columns
    assert df["price_usd"].min() >= 8000.0
    assert df["area"].min() >= 12.0
    assert set(df["district"].unique()) == set(TASHKENT_DISTRICTS)
    # Verify floor <= total_floors whenever both present
    both = df["floor"].notna() & df["total_floors"].notna()
    assert bool((df.loc[both, "floor"] <= df.loc[both, "total_floors"]).all())

