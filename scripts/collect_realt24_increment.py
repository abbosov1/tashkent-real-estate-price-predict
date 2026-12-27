"""Opt-in small Realt24 snapshot, distinct from the locked training artifacts."""
import argparse
import json
import math
import time
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.robotparser import RobotFileParser

import pandas as pd
from requests.adapters import HTTPAdapter
from bs4 import BeautifulSoup

from src.data_collection.base_collector import AccessRestrictionError
from src.data_collection.source_realt24 import Realt24Collector, REALT24_CATEGORIES
from src.data_collection.parser import parse_realt24_catalog_html, normalize_realt24_record
from src.data_collection.validators import validate_collected_record
from src.data_collection.normalizer import normalize_property_type
from src.config import TASHKENT_DISTRICTS, TASHKENT_LAT_BOUNDS, TASHKENT_LON_BOUNDS
from src.data.cleaner import haversine_meters

CATEGORIES = dict(zip(('apartments', 'houses', 'townhouses'), zip(REALT24_CATEGORIES, ('Apartment', 'House', 'Townhouse'))))
PREVIOUS_REQUIRED = ['district','property_type','area','latitude','longitude','published_at']
PREVIOUS_RADIUS_M = 160  # 75m property proximity + rounding uncertainty at 0.001 degrees

SOURCE = "https://realt24.uz/"
HISTORY = Path("data/interim/collected_listings.parquet")
HISTORY_COLUMNS = ["listing_id", "source", "listing_url", "district", "property_type", "rooms",
                   "floor", "area", "latitude", "longitude", "published_at"]
FEATURES = ["source", "listing_id", "listing_url", "price_usd", "area", "rooms", "district",
            "floor", "total_floors", "building_type", "property_type", "condition",
            "latitude", "longitude", "published_at", "collected_at", "price_kind"]



def read_previous(paths):
    """Read only allowed dedup fields from private snapshots; never print identifiers."""
    frames = []
    for path in paths:
        frame = pd.read_csv(path, usecols=lambda c: c in HISTORY_COLUMNS or c == "price_kind",
                            dtype={"listing_id": str, "listing_url": str})
        if not set(PREVIOUS_REQUIRED).issubset(frame.columns):
            raise ValueError("Previous candidate CSV missing geography, area, type or publication columns")
        if "price_kind" in frame and not frame.price_kind.eq("residential_sale_asking_usd").all():
            raise ValueError("Previous sample must contain residential sale asking prices")
        if "source" in frame and not frame.source.eq("realt24").all():
            raise ValueError("Previous sample must contain only Realt24 candidates")
        times = pd.to_datetime(frame.published_at, utc=True, errors="coerce")
        if (not frame.district.isin(TASHKENT_DISTRICTS).all()
                or not frame.property_type.isin(["Apartment", "House", "Townhouse"]).all()
                or not frame.area.between(8, 3000).all()
                or not frame.latitude.between(*TASHKENT_LAT_BOUNDS).all()
                or not frame.longitude.between(*TASHKENT_LON_BOUNDS).all()
                or times.isna().any()):
            raise ValueError("Previous candidate CSV has invalid dedup features")
        frame["source"] = "realt24"
        frames.append(frame.reindex(columns=HISTORY_COLUMNS))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=HISTORY_COLUMNS)


def identity_sets(frame):
    # Sanitized prior snapshots may intentionally have no source IDs or listing URLs.
    ids = {(str(row.source), str(row.listing_id)) for row in frame.itertuples()
           if pd.notna(row.listing_id) and str(row.listing_id).strip()}
    urls = {str(url) for url in frame.listing_url.dropna() if str(url).strip()}
    return ids, urls


def possible_match(frame, rec, radius):
    pool = frame[(frame.district == rec["district"]) & (frame.property_type == rec["property_type"])]
    pool = pool[(pool.area - rec["area"]).abs() <= 2]
    return any(pd.isna(row.latitude) or pd.isna(row.longitude) or
               haversine_meters(rec["latitude"], rec["longitude"], float(row.latitude),
                                float(row.longitude)) <= radius for row in pool.itertuples())


def category_ok(raw, rec, expected):
    """Check explicit structured property category, not an apartment-like room count."""
    if expected is None:
        return True
    title = str(raw.get("name") or raw.get("secondaryName") or "").lower()
    sub = raw.get("subCategory") or {}
    if not isinstance(sub, dict):
        return False
    structured = normalize_property_type(f"{sub.get('key', '')} {sub.get('name', '')}")
    if expected == "House":
        # Exclude land-only listings even if portal categorizes them as houses.
        explicit_building = any(s in title for s in ("дом", "коттедж", "дач", "house", "hovli"))
        land_only = any(s in title for s in ('участок', 'земель', 'земля', 'без дома', 'под дом', 'под строительство'))
        if structured != "House" or not explicit_building or land_only or "таунхаус" in title:
            return False
        # Legacy normalizer interprets 'комнат' as Apartment before checking 'дом'.
        rec["property_type"] = "House"
        return True
    return rec["property_type"] == expected and structured == expected


def fetch_strict(collector, url):
    """No automatic redirect/retry or continuing after any unexpected HTTP result."""
    collector._respect_rate_limit()
    try:
        response = collector.session.get(url, timeout=collector.timeout_seconds, allow_redirects=False)
    finally:
        collector._last_request_ts = time.monotonic()
    if response.status_code in (401, 403, 429):
        raise AccessRestrictionError(f"Access restricted ({response.status_code}); stopped")
    if response.status_code != 200:
        raise RuntimeError(f"Unexpected HTTP {response.status_code}; stopped without writing")
    return response.text


def terms_present(html):
    text = " ".join(BeautifulSoup(html, "lxml").get_text(" ", strip=True).lower().split())
    return ("воспроизводство" in text and "использование информации" in text
            and "возможно с указанием ссылки на сайт" in text)


def catalog_url(category, page):
    base, _ = CATEGORIES[category]
    if not 1 <= page <= 60:
        raise ValueError("Start and end catalog pages must be between 1 and 60")
    return base if page == 1 else f"{base}?page={page}"


def collect_bounded(c, category, start_page, pages, max_items, observed):
    if category not in CATEGORIES or not 1 <= pages <= 5 or not 1 <= max_items <= 100:
        raise ValueError("Only approved categories and small batches are allowed")
    catalog_url(category, start_page + pages - 1)
    rules = fetch_strict(c, SOURCE + "robots.txt")
    if not any(line.strip().lower().startswith("user-agent:") for line in rules.splitlines()):
        raise RuntimeError("Unexpected robots response; stopped")
    robots = RobotFileParser()
    robots.parse(rules.splitlines())
    agent = c.session.headers['User-Agent']
    delay, rate = robots.crawl_delay(agent), robots.request_rate(agent)
    if delay is not None:
        c.min_interval_seconds = max(c.min_interval_seconds, delay)
    if rate is not None:
        c.min_interval_seconds = max(c.min_interval_seconds, rate.seconds / max(1, rate.requests))
    # Require the known explicit wildcard pagination rule separately.
    wildcard_allow = any(line.strip().lower() == "allow: /*?page=*$" for line in rules.splitlines())
    result, pages_read = [], 0
    for page in range(start_page, start_page + pages):
        url = catalog_url(category,page)
        if (page > 1 and not wildcard_allow) or not robots.can_fetch(c.session.headers["User-Agent"], url):
            raise RuntimeError("Current robots rules do not permit requested catalog URL; stopped")
        html = fetch_strict(c, url)
        if not terms_present(html):
            raise RuntimeError("Expected attribution/reproduction notice not verified; stopped without writing")
        try:
            items, meta = parse_realt24_catalog_html(html, observed.isoformat())
        except Exception:
            raise RuntimeError("Unexpected catalog format; stopped without writing") from None
        del html
        if not items:
            raise RuntimeError("Catalog returned no records; stopped without writing")
        result.extend(items[:min(20, max_items - len(result))])
        pages_read += 1
        if len(result) >= max_items or (meta.get("totalPages") and page >= int(meta["totalPages"])):
            break
    return result, pages_read


def coverage(result):
    return {
        "districts": int(result.district.nunique()),
        "by_district": {str(k):int(v) for k,v in result.district.value_counts().items()},
        "by_property_type": {str(k):int(v) for k,v in result.property_type.value_counts().items()},
        "missing_rooms": int(result.rooms.isna().sum()),
        "missing_floor": int(result.floor.isna().sum()),
        "house_land_area": "not measured; do not train a detached-house land model from these fields",
    }


def filter_incremental(items, historic, observed_at, previous=None, expected_type=None):
    """Conservative candidate screen; keep only public model features and provenance."""
    old = historic.copy()
    newest = pd.to_datetime(old.published_at, utc=True, errors="coerce").max()
    if pd.isna(newest):
        raise ValueError("No historical UTC boundary available; cannot claim newer holdout")
    seen_ids, seen_urls = identity_sets(old)
    prior = previous if previous is not None else pd.DataFrame(columns=HISTORY_COLUMNS)
    prior_ids, prior_urls = identity_sets(prior)
    counts = dict(screened=0, schema_valid=0, known_id_or_url=0, possible_relisting=0,
                  invalid_or_missing_time_geo=0, not_newer_than_history=0, candidates=0,
                  wrong_category=0, known_previous_id_or_url=0, possible_previous_relisting=0,
                  non_usd=0, schema_invalid=0)
    accepted = []
    for raw in items:
        counts["screened"] += 1
        if str(raw.get("currency") or "").lower() != "usd":
            counts["non_usd"] += 1
            continue
        try:
            rec = normalize_realt24_record(raw, 12084.47)  # unused UZS field only
            if not category_ok(raw, rec, expected_type):
                counts["wrong_category"] += 1
                continue
            ok, _ = validate_collected_record(rec)
        except (TypeError, ValueError, OverflowError):
            counts["schema_invalid"] += 1
            continue
        if not ok or not all(math.isfinite(rec[k]) for k in ("price_usd", "area")):
            counts["schema_invalid"] += 1
            continue
        counts["schema_valid"] += 1
        key = (rec["source"], rec["listing_id"])
        if key in seen_ids or rec["listing_url"] in seen_urls:
            counts["known_id_or_url"] += 1
            continue
        if key in prior_ids or rec["listing_url"] in prior_urls:
            counts["known_previous_id_or_url"] += 1
            continue
        published = pd.to_datetime(rec["published_at"], utc=True, errors="coerce")
        if (pd.isna(published) or published > observed_at or rec["latitude"] is None
                or rec["longitude"] is None or not all(math.isfinite(rec[k]) for k in ("latitude", "longitude"))):
            counts["invalid_or_missing_time_geo"] += 1
            continue
        if published <= newest:
            counts["not_newer_than_history"] += 1
            continue
        if possible_match(old, rec, 75):
            counts["possible_relisting"] += 1
            continue
        if possible_match(prior, rec, PREVIOUS_RADIUS_M):
            counts["possible_previous_relisting"] += 1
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
    p.add_argument("--category", choices=CATEGORIES, default="apartments")
    p.add_argument("--start-page", type=int, choices=range(1, 61), default=1)
    p.add_argument("--pages", type=int, choices=range(1, 6), default=3)
    p.add_argument("--max-items", type=int, choices=range(1, 101), default=100)
    p.add_argument("--previous-csv", type=Path, action="append", default=[], help="Private prior candidate snapshot; may omit source IDs/URLs")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--source-terms-confirmed", action="store_true", required=True)
    args = p.parse_args()
    if args.output.suffix != ".csv" or args.output.exists() or args.output.with_suffix(".json").exists():
        p.error("Output must be a new CSV and JSON sidecar; existing files are never overwritten")
    if (args.output.resolve().is_relative_to(Path("data").resolve())
            and not args.output.resolve().is_relative_to(Path("data/incremental").resolve())):
        p.error("Do not write incremental candidates into raw, interim, processed or locked datasets")
    if args.start_page + args.pages - 1 > 60:
        p.error("Requested range ends after page 60")
    historic = pd.read_parquet(HISTORY, columns=HISTORY_COLUMNS)
    previous = read_previous(args.previous_csv)
    observed = pd.Timestamp(datetime.now(UTC))
    with TemporaryDirectory() as directory:
        c = Realt24Collector(raw_dir=Path(directory), min_interval_seconds=1.2)
        c.max_transient_attempts = 1
        c.session.mount("https://", HTTPAdapter(max_retries=0))
        c.session.max_redirects = 0
        all_items, pages_read = collect_bounded(c, args.category, args.start_page, args.pages, args.max_items, observed)
    result, counts, historic_max = filter_incremental(all_items, historic, pd.Timestamp(datetime.now(UTC)),
                                                       previous, CATEGORIES[args.category][1])
    meta = {"source_attribution": SOURCE, "terms_checked": "operator-confirmed and current catalog attribution notice verified at run",
            "catalog": CATEGORIES[args.category][0], "category": args.category, "start_page": args.start_page,
            "pages_read": pages_read, "max_items": args.max_items, "historical_rows": len(historic),
            "previous_candidate_rows": len(previous), "previous_proximity_radius_m": PREVIOUS_RADIUS_M,
            "historical_max_published_at": historic_max, "counts": counts,
            "semantics": "candidate asking prices, not verified distinct properties or training additions",
            "coordinate_precision_decimal_places": 3, "coverage": coverage(result),
            "unique_estimate": "deduplicated eligible candidates only; true property identities unverified",
            "recommended_use": "holdout diagnostic pending cross-snapshot review; no model promotion"}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="") as file:
        result.to_csv(file, index=False)
    with args.output.with_suffix(".json").open("x", encoding="utf-8") as file:
        json.dump(meta, file, ensure_ascii=False, indent=2)
    print(meta)


if __name__ == "__main__":
    main()
