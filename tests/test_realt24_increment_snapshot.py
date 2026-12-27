import unittest
import pandas as pd
from scripts.collect_realt24_increment import FEATURES, filter_incremental


class IncrementalSnapshotTests(unittest.TestCase):
    def test_public_features_only_and_no_old_or_duplicate_rows(self):
        old = pd.DataFrame([{
            "listing_id": "old", "source": "realt24", "listing_url": "https://realt24.uz/ru/listing/old/",
            "district": "Chilonzor", "property_type": "Apartment", "rooms": 2, "floor": 4,
            "area": 60., "latitude": 41.285, "longitude": 69.205,
            "published_at": "2026-12-05T10:00:00Z",
        }])
        def item(i, lat=41.285, longitude=69.205, published="2026-12-26T12:00:00Z"):
            return {"id": i, "currency": "usd", "price": {"usd": 72000},
                    "name": "2-комнатная квартира − 60 м², 4/9 этаж",
                    "description": "Synthetic contact 998901112233",
                    "phone": "998901112233",
                    "address": {"fullAddress": "Ташкент, Чиланзарский район, synthetic street",
                                "geoLocation": {"latitude": lat, "longitude": longitude}},
                    "subCategory": {"key": "newflatsale", "name": "Квартира в новостройке"},
                    "publishedAt": published, "_collected_at": "2026-12-27T12:00:00Z"}
        observed = pd.Timestamp("2026-12-27T12:00:00Z")
        raw = [item("old"), item("near", 41.28501), item("missing", None, None),
               item("bad-time", 41.31, 69.24, "nonsense"), item("older", 41.31, 69.24, "2026-12-01T12:00:00Z"),
               item("future", 41.31, 69.24, "2026-12-28T00:00:00Z"),
               item("fresh", 41.31234, 69.24123), item("fresh-relist", 41.31235, 69.24124)]
        df, counts, _ = filter_incremental(raw, old, observed)
        self.assertEqual(counts["known_id_or_url"], 1)
        self.assertEqual(counts["possible_relisting"], 2)
        self.assertEqual(counts["invalid_or_missing_time_geo"], 3)
        self.assertEqual(counts["not_newer_than_history"], 1)
        self.assertEqual(counts["candidates"], 1)
        self.assertEqual(list(df.columns), FEATURES)
        self.assertEqual(df.iloc[0].listing_id, "fresh")
        self.assertEqual(df.iloc[0].latitude, 41.312)
        self.assertEqual(df.iloc[0].price_kind, "residential_sale_asking_usd")
        self.assertNotIn("998901112233", df.to_csv(index=False))
        self.assertNotIn("synthetic street", df.to_csv(index=False))
        self.assertEqual(len(old), 1)


if __name__ == "__main__":
    unittest.main()
