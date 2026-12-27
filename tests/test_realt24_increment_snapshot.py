import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import pandas as pd
from scripts.collect_realt24_increment import (FEATURES, HISTORY_COLUMNS, SOURCE, CATEGORIES,
    category_ok, collect_bounded, coverage, fetch_strict, filter_incremental, read_previous, terms_present)
from src.data_collection.base_collector import AccessRestrictionError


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

class BoundedExpansionTests(unittest.TestCase):
    def test_house_category_does_not_turn_room_counts_into_apartments(self):
        house = {"name":"Дом, 5-комнат, 160 м²", "subCategory":{"key":"housesale","name":"Дома и коттеджи"}}
        record = {"property_type":"Apartment"}
        self.assertTrue(category_ok(house, record, "House"))
        self.assertEqual(record["property_type"], "House")
        self.assertFalse(category_ok(dict(house,name="Участок под дом 160 м²"), record,"House"))
        self.assertFalse(category_ok(dict(house,subCategory={"name":"Квартира"}),record,"House"))
        self.assertFalse(category_ok(house,record,"Apartment"))
        self.assertTrue(category_ok({"name":"Таунхаус 140 м²","subCategory":{"name":"Таунхаус"}},{"property_type":"Townhouse"},"Townhouse"))

    def test_previous_sanitized_rounding_quarantines_possible_relist(self):
        historic = pd.DataFrame([{"source":"realt24","listing_id":"historic","listing_url":"https://realt24.uz/ru/listing/historic/",
            "district":"Chilonzor","property_type":"Apartment","rooms":2,"floor":4,"area":55.,
            "latitude":41.285,"longitude":69.205,"published_at":"2026-12-05T10:00:00Z"}], columns=HISTORY_COLUMNS)
        previous = pd.DataFrame([{"district":"Chilonzor","property_type":"House","area":160.,
           "latitude":41.312,"longitude":69.241,"published_at":"2026-12-26T12:00:00Z"}])
        def item(i, lat):
            return {"id":i,"currency":"usd","price":{"usd":125000},
                "name":"Дом, 5-комнат, 160 м²","subCategory":{"name":"Дома и коттеджи"},
                "address":{"fullAddress":"Ташкент, Чиланзарский район", "geoLocation":{"latitude":lat,"longitude":69.241}},
                "publishedAt":"2026-12-26T13:00:00Z","_collected_at":"2026-12-27T12:00:00Z"}
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"previous.csv"
            previous.to_csv(path,index=False)
            prior=read_previous([path])
            before=path.read_bytes()
            data, counts, _ = filter_incremental([item("maybe",41.313),item("fresh-house",41.32)],
                historic,pd.Timestamp("2026-12-27T12:00:00Z"),prior,"House")
            self.assertEqual(counts["possible_previous_relisting"],1)
            self.assertEqual(counts["candidates"],1)
            self.assertEqual(coverage(data)["by_property_type"],{"House":1})
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(len(historic), 1)

    def test_bounded_pagination_and_stop_on_terms_robots_and_http(self):
        notice = "<footer>Воспроизводство, копирование и иное использование информации возможно с указанием ссылки на сайт</footer>"
        self.assertTrue(terms_present(notice))
        self.assertFalse(terms_present("<h1>Sign in</h1>"))
        robots = "User-agent: *\nAllow: /\nAllow: /*?page=*$"
        c = SimpleNamespace(session=SimpleNamespace(headers={"User-Agent":"Test"}))
        with patch("scripts.collect_realt24_increment.fetch_strict",side_effect=[robots,notice,notice]) as fetch, patch(
               "scripts.collect_realt24_increment.parse_realt24_catalog_html",return_value=([{}]*25,{"totalPages":8})):
            records, n = collect_bounded(c,"houses",2,5,25,pd.Timestamp("2026-12-27T12:00:00Z"))
            self.assertEqual((len(records),n),(25,2))
            self.assertEqual([call.args[1] for call in fetch.call_args_list],
                [SOURCE+"robots.txt",CATEGORIES["houses"][0]+"?page=2",CATEGORIES["houses"][0]+"?page=3"])
        with patch("scripts.collect_realt24_increment.fetch_strict",side_effect=[robots,"<h1>Login</h1>"]) as fetch:
            with self.assertRaises(RuntimeError):
                collect_bounded(c,"townhouses",1,2,40,pd.Timestamp("2026-12-27T12:00:00Z"))
            self.assertEqual(fetch.call_count,2)
        with patch("scripts.collect_realt24_increment.fetch_strict",return_value="User-agent: *\nDisallow: /"):
            with self.assertRaises(RuntimeError):
                collect_bounded(c,"houses",1,1,20,pd.Timestamp("2026-12-27T12:00:00Z"))
        for code in (301, 401, 403, 429, 500):
            mock_session=SimpleNamespace(get=lambda *a,**kw: SimpleNamespace(status_code=code,text=""))
            fake=SimpleNamespace(session=mock_session,timeout_seconds=1,_respect_rate_limit=lambda:None)
            with self.assertRaises(AccessRestrictionError if code in (401,403,429) else RuntimeError):
                fetch_strict(fake,SOURCE+"robots.txt")


if __name__ == "__main__":
    unittest.main()
