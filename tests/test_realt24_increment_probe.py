import unittest
import pandas as pd
from scripts.probe_realt24_increment import screen


class IncrementProbeTests(unittest.TestCase):
    def test_known_near_uncertain_and_fresh(self):
        old = pd.DataFrame([{
            "listing_id": "old", "source": "realt24", "listing_url": "https://realt24.uz/ru/listing/old/",
            "district": "Chilonzor", "property_type": "Apartment", "rooms": 2, "floor": 4,
            "area": 60., "latitude": 41.285, "longitude": 69.205,
        }])
        def item(i, lat=41.285, longitude=69.205, time="2026-12-27T00:00:00Z"):
            return {"id": i, "currency": "usd", "price": {"usd": 72000},
                    "name": "2-комнатная квартира − 60 м², 4/9 этаж",
                    "description": "Synthetic test contact 998901112233",
                    "address": {"fullAddress": "Ташкент, Чиланзарский район",
                                "geoLocation": {"latitude": lat, "longitude": longitude}},
                    "subCategory": {"key": "newflatsale", "name": "Квартира в новостройке"},
                    "publishedAt": time, "_collected_at": "2026-12-27T12:00:00Z"}
        raw = [item("old"), item("near", 41.28501), item("missing", None, None),
               item("bad-time", 41.3, 69.3, "nonsense"), item("fresh", 41.31, 69.24),
               item("fresh-relist", 41.31001, 69.24001)]
        out = screen(raw, old)
        self.assertEqual(out["screened"], 6)
        self.assertEqual(out["known_ids_or_urls"], 1)
        self.assertEqual(out["possible_relistings"], 2)
        self.assertEqual(out["missing_time_or_geo"], 2)
        self.assertEqual(out["candidates_pending_cross_snapshot_review"], 1)
        self.assertNotIn("998901112233", str(out))
        self.assertNotIn("fresh", str(out))
        self.assertEqual(len(old), 1)


if __name__ == "__main__":
    unittest.main()
