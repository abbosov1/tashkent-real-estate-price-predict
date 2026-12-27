"""Opt-in small Realt24 snapshot, distinct from the locked training artifacts."""
import argparse
import json
import math
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.robotparser import RobotFileParser

import pandas as pd
from requests.adapters import HTTPAdapter

from src.data_collection.base_collector import USER_AGENT
from src.data_collection.source_realt24 import Realt24Collector, REALT24_CATEGORIES
from src.data_collection.parser import parse_realt24_catalog_html, normalize_realt24_record
from src.data_collection.validators import validate_collected_record
from src.data.cleaner import haversine_meters

SOURCE = "https://realt24.uz/"
HISTORY = Path("data/interim/collected_listings.parquet")
HISTORY_COLUMNS = ["listing_id", "source", "listing_url", "district", "property_type", "rooms",
                   "floor", "area", "latitude", "longitude", "published_at"]
FEATURES = ["source", "listing_id", "listing_url", "price_usd", "area", "rooms", "district",
            "floor", "total_floors", "building_type", "property_type", "condition",
            "latitude", "longitude", "published_at", "collected_at", "price_kind"]


def filter_incremental(items, historic, observed_at):
    """Conservative candidate screen; keep only public model features and provenance."""
    old = historic.copy()
    newest = pd.to_datetime(old.published_at, utc=True, errors="coerce").max()
    if pd.isna(newest):
        raise ValueError("No historical UTC boundary available; cannot claim newer holdout")
    seen_ids = set(zip(old.source.astype(str), old.listing_id.astype(str)))
    seen_urls = set(old.listing_url.astype(str))
    counts = dict(screened=0, schema_valid=0, known_id_or_url=0, possible_relisting=0,
                  invalid_or_missing_time_geo=0, not_newer_than_history=0, candidates=0)
    accepted = []
    for raw in items:
        counts["screened"] += 1
        if str(raw.get("currency") or "").lower() != "usd":
            continue
        try:
            rec = normalize_realt24_record(raw, 12084.47)  # unused UZS field only
            ok, _ = validate_collected_record(rec)
        except (TypeError, ValueError, OverflowError):
            continue
        if not ok or not all(math.isfinite(rec[k]) for k in ("price_usd", "area")):
            continue
        counts["schema_valid"] += 1
        key = (rec["source"], rec["listing_id"])
        if key in seen_ids or rec["listing_url"] in seen_urls:
            counts["known_id_or_url"] += 1
            continue
        published = pd.to_datetime(rec["published_at"], utc=True, errors="coerce")
        if (pd.isna(published) or published > observed_at or rec["latitude"] is None
                or rec["longitude"] is None or not all(math.isfinite(rec[k]) for k in ("latitude", "longitude"))):
            counts["invalid_or_missing_time_geo"] += 1
            continue
        if published <= newest:
            counts["not_newer_than_history"] += 1
            continue
        pool = old[(old.district == rec["district"]) & (old.property_type == rec["property_type"])]
        pool = pool[(pool.area - rec["area"]).abs() <= 2]
        if any(pd.isna(row.latitude) or pd.isna(row.longitude) or
               haversine_meters(rec["latitude"], rec["longitude"], float(row.latitude),
                                float(row.longitude)) <= 75
               for row in pool.itertuples()):
            counts["possible_relisting"] += 1
            continue
        # Exact coordinates retained only in memory for within-batch checks.
        old = pd.concat([old, pd.DataFrame([{k: rec[k] for k in HISTORY_COLUMNS}])], ignore_index=True)
        seen_ids.add(key)
        seen_urls.add(rec["listing_url"])
        row = {k: rec[k] for k in FEATURES if k != "price_kind"}
        row["latitude"] = round(rec["latitude"], 3)
        row["longitude"] = round(rec["longitude"], 3)
        row["published_at"] = published.isoformat()
        row["collected_at"] = observed_at.isoformat()
        row["price_kind"] = "residential_sale_asking_usd"
        accepted.append(row)
    counts["candidates"] = len(accepted)
    return pd.DataFrame(accepted, columns=FEATURES), counts, newest.isoformat()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pages", type=int, choices=range(1, 6), default=3)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--source-terms-confirmed", action="store_true", required=True)
    args = p.parse_args()
    if args.output.suffix != ".csv" or args.output.exists() or args.output.with_suffix(".json").exists():
        p.error("Output must be a new CSV and JSON sidecar; existing files are never overwritten")
    if args.output.resolve().is_relative_to(Path("data/processed").resolve()):
        p.error("Do not write incremental candidates into processed or locked datasets")
    historic = pd.read_parquet(HISTORY, columns=HISTORY_COLUMNS)
    all_items = []
    observed = pd.Timestamp(datetime.now(UTC))
    with TemporaryDirectory() as directory:
        c = Realt24Collector(raw_dir=Path(directory), min_interval_seconds=1.2)
        c.max_transient_attempts = 1
        c.session.mount("https://", HTTPAdapter(max_retries=0))
        c.session.max_redirects = 0
        rules = c.fetch_html(SOURCE + "robots.txt")
        robots = RobotFileParser()
        robots.parse(rules.splitlines())
        # Python's RobotFileParser does not interpret all wildcard extensions;
        # require the known explicitly allowed pagination rule before any page >1.
        wildcard_allow = any(line.strip().lower() == "allow: /*?page=*$" for line in rules.splitlines())
        base = REALT24_CATEGORIES[0]
        pages_read = 0
        for page in range(1, args.pages + 1):
            url = base if page == 1 else f"{base}?page={page}"
            if (page > 1 and not wildcard_allow) or not robots.can_fetch(c.session.headers["User-Agent"], url):
                raise RuntimeError("Current robots rules do not permit requested catalog URL; stopped")
            raw_html = c.fetch_html(url)  # existing method stops on 401/403/429
            try:
                items, meta = parse_realt24_catalog_html(raw_html, observed.isoformat())
            except Exception:
                raise RuntimeError("Unexpected catalog format; stopped without writing") from None
            del raw_html
            if not items:
                raise RuntimeError("Catalog returned no records; stopped without writing")
            all_items.extend(items[:20])
            pages_read += 1
            if meta.get("totalPages") and page >= int(meta["totalPages"]):
                break
    result, counts, historic_max = filter_incremental(all_items, historic, pd.Timestamp(datetime.now(UTC)))
    meta = {"source_attribution": SOURCE, "terms_checked": "operator-confirmed at run",
            "catalog": REALT24_CATEGORIES[0], "pages_read": pages_read, "historical_rows": len(historic),
            "historical_max_published_at": historic_max, "counts": counts,
            "semantics": "candidate asking prices, not verified distinct properties or training additions",
            "coordinate_precision_decimal_places": 3,
            "recommended_use": "holdout diagnostic pending cross-snapshot review; no model promotion"}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="") as file:
        result.to_csv(file, index=False)
    with args.output.with_suffix(".json").open("x", encoding="utf-8") as file:
        json.dump(meta, file, ensure_ascii=False, indent=2)
    print(meta)


if __name__ == "__main__":
    main()
