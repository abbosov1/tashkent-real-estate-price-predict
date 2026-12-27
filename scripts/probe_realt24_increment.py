"""Bounded, explicitly opted-in incremental catalog probe. No raw output."""
import argparse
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-terms-confirmed', action='store_true', required=True,
                        help='Confirm current source terms allow this bounded use with attribution')
    parser.parse_args()
    # Use only the existing approved Tashkent apartment catalog and one page.
    # This is a count probe, not a recurring collection job or permission grant.
    url = REALT24_CATEGORIES[0]
    with TemporaryDirectory() as directory:
        c = Realt24Collector(raw_dir=Path(directory), min_interval_seconds=1.2)
        c.max_transient_attempts = 1
        c.session.mount("https://", HTTPAdapter(max_retries=0))
        c.session.headers.update({"User-Agent": USER_AGENT})
        robots = RobotFileParser()
        robots.parse(c.fetch_html("https://realt24.uz/robots.txt").splitlines())
        if not robots.can_fetch(USER_AGENT, url):
            raise RuntimeError("robots.txt does not permit catalog; stopped")
        # Keep raw page and parser output entirely in memory; no contacts,
        # descriptions, exact addresses, or raw listings are logged or uploaded.
        items, _ = parse_realt24_catalog_html(c.fetch_html(url), datetime.now(UTC).isoformat())
    # The historical source IDs, URLs and numeric metadata are sufficient for
    # duplicate checks; do not read old titles/descriptions/contact fields.
    old = pd.read_parquet("data/interim/collected_listings.parquet", columns=[
        "listing_id", "source", "listing_url", "district", "property_type", "rooms",
        "floor", "area", "latitude", "longitude",
    ])
    print(screen(items, old))


def screen(items, old):
    """Return aggregate-only conservative counts; no candidate rows are published."""
    ids = set(zip(old.source.astype(str), old.listing_id.astype(str)))
    urls = set(old.listing_url.astype(str))
    # USD-only candidates: no stale FX conversion in price labels. Historical
    # FX rate is used only for the unused price_uzs schema field.
    valid = known = similar = uncertain = 0
    accepted = []
    for item in items[:20]:
        if str(item.get('currency') or '').lower() != 'usd':
            continue
        rec = normalize_realt24_record(item, 12084.47)
        ok, _ = validate_collected_record(rec)
        if not ok or not all(math.isfinite(rec[field]) for field in ('price_usd', 'area')):
            continue
        valid += 1
        key = (rec["source"], rec["listing_id"])
        if key in ids or rec["listing_url"] in urls:
            known += 1
            continue
        # Conservatively quarantine records which may be relistings. Without
        # precise coordinates we cannot verify a new property, even if ID is new.
        if rec["latitude"] is None or rec["longitude"] is None or pd.isna(pd.to_datetime(rec["published_at"], utc=True, errors="coerce")):
            uncertain += 1
            continue
        pool = old[(old.district == rec["district"]) & (old.property_type == rec["property_type"])]
        pool = pool[(pool.area - rec["area"]).abs() <= 2]
        if any(pd.isna(row.latitude) or pd.isna(row.longitude) or
            haversine_meters(rec["latitude"], rec["longitude"], float(row.latitude), float(row.longitude)) <= 75
            for row in pool.itertuples()):
            similar += 1
            continue
        # Count accepted candidates, not proven distinct properties or dataset additions.
        accepted.append({field: rec[field] for field in ('listing_id', 'source', 'listing_url', 'district', 'property_type', 'rooms', 'floor', 'area', 'latitude', 'longitude')})
        old = pd.concat([old, pd.DataFrame([accepted[-1]])], ignore_index=True)
        ids.add(key)
        urls.add(rec["listing_url"])
    return {"source": "https://realt24.uz/", "screened": min(len(items), 20), "schema_valid": valid,
           "known_ids_or_urls": known, "possible_relistings": similar,
           "missing_time_or_geo": uncertain, "candidates_pending_cross_snapshot_review": len(accepted)}


if __name__ == "__main__":
    main()
