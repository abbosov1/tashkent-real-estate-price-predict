"""No-network aggregate market comparisons. All values are synthetic software test fixtures."""
from __future__ import annotations

import unittest

import pandas as pd

from scripts.compare_uyscan_market_context import benchmark, validate_source


def fixture_partition(n: int, prefix: str) -> pd.DataFrame:
    return pd.DataFrame([
        {"property_group_id": f"{prefix}{i}", "property_type": "Apartment",
         "district": "Chilonzor", "rooms": 2, "area": 50, "price_usd": 50000 + 100 * i}
        for i in range(n)
    ])


def fixture_source() -> pd.DataFrame:
    base = {
        "date": "2026-12-06", "updated_at": "2026-12-06T08:04:20+05:00",
        "scope": "chilanzar", "district_en": "Chilanzar", "district_uz": "Chilonzor",
        "rooms": "all", "market": "all", "listings": 100,
        "median_price_usd": 50000, "median_usd_per_m2": 1000,
    }
    return pd.DataFrame([
        base, {**base, "rooms": "2"}, {**base, "rooms": "1"},
        {**base, "market": "new"},
        {**base, "scope": "city", "district_en": "Tashkent", "district_uz": "Toshkent"},
    ])


def compare(train: pd.DataFrame, val: pd.DataFrame, source: pd.DataFrame) -> dict:
    return benchmark(train, val, source, source_date="2026-12-06",
                     historical_snapshot_date="2026-12-06", source_sha256="fixture")


class MarketContextTest(unittest.TestCase):
    def test_group_medians_and_matching_population(self) -> None:
        train = fixture_partition(30, "tr")
        # A relist gets no extra group weight; unsupported property type is excluded.
        train = pd.concat([
            train, train.iloc[[0]],
            pd.DataFrame([{"property_group_id": "house", "property_type": "House",
                           "district": "Chilonzor", "rooms": 2, "area": 50, "price_usd": 900000}]),
        ], ignore_index=True)
        result = compare(train, fixture_partition(20, "va"), fixture_source())
        self.assertEqual(result["source_minus_historical_snapshot_days"], 0)
        subset = result["partitions"]["train"]
        self.assertEqual(subset["compared_cells"], 2)
        self.assertEqual(subset["unreportable_cells"], 1)
        self.assertEqual(result["partitions"]["validation"]["compared_cells"], 2)
        cell = next(row for row in subset["cells"] if row["rooms"] == "2")
        self.assertEqual(cell["local_property_groups"], 30)
        self.assertEqual(cell["local_listing_rows"], 31)
        self.assertEqual(cell["local_median_asking_usd"], 51450)
        self.assertEqual(cell["local_median_asking_usd_per_m2"], 1029)
        self.assertEqual(cell["local_minus_external_asking_pct"], 2.9)
        self.assertEqual(cell["local_minus_external_usd_per_m2_pct"], 2.9)
        self.assertNotIn("property_group_id", str(result))

    def test_reject_invalid_source_and_group_overlap(self) -> None:
        source = fixture_source()
        bad = [
            source.assign(date="2026-12-07"),
            source.assign(phone="unexpected-column"),
            pd.concat([source, source.iloc[[0]]]),
            source.assign(listings=-1),
            source.assign(updated_at="2026-12-07T00:00:00+05:00"),
            source.assign(scope="unrecognized", district_en="unrecognized", district_uz="unrecognized").iloc[[0]],
            source.assign(district_uz="Mirabad").iloc[[0]],
        ]
        for frame in bad:
            with self.subTest(columns=tuple(frame.columns), rows=len(frame)):
                with self.assertRaises(ValueError):
                    validate_source(frame, "2026-12-06")
        train = fixture_partition(30, "tr")
        with self.assertRaisesRegex(ValueError, "overlap"):
            compare(train, train, source)

    def test_small_support_null_rooms_and_unknown_external_prices(self) -> None:
        train = fixture_partition(30, "tr")
        train.loc[0, "rooms"] = None
        val = fixture_partition(3, "small")
        source = fixture_source()
        source.loc[source["rooms"] == "2", "median_usd_per_m2"] = None
        result = compare(train, val, source)
        by_room = {r["rooms"]: r for r in result["partitions"]["train"]["cells"]}
        self.assertEqual(by_room["all"]["local_property_groups"], 30)
        self.assertEqual(by_room["2"]["local_property_groups"], 29)
        self.assertEqual(by_room["2"]["status"], "missing_external_median")
        self.assertEqual(by_room["1"]["status"], "insufficient_support")
        self.assertNotIn("local_median_asking_usd", by_room["2"])
        self.assertEqual(result["partitions"]["validation"]["compared_cells"], 0)


if __name__ == "__main__":
    unittest.main()
