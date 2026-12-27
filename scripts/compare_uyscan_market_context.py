"""Compare historical apartment-sale train/validation medians with licensed UyScan aggregates.

Read only explicit locally supplied files; no fetching, model inference, fitting or held-out data.
Output aggregate-only JSON; source strata overlap and must not be summed.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd

SOURCE_URL = "https://www.uyscan.uz/open-data/uyscan-districts-latest.csv"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
SOURCE_ATTRIBUTION = "UyScan, uyscan.uz"
SOURCE_COLUMNS = {
    "date", "updated_at", "scope", "district_ru", "district_uz", "district_en",
    "rooms", "market", "listings", "median_price_usd", "median_usd_per_m2",
    "p25_usd_per_m2", "p75_usd_per_m2", "median_area_m2", "new_listings", "price_drops",
}
REQUIRED_SOURCE = {
    "date", "updated_at", "scope", "rooms", "market", "listings",
    "median_price_usd", "median_usd_per_m2",
}
LOCAL_COLUMNS = ["property_group_id", "property_type", "district", "rooms", "area", "price_usd"]
DISTRICT_ALIASES = {
    "bektemir": "Bektemir", "chilonzor": "Chilonzor", "chilanzar": "Chilonzor",
    "mirabad": "Mirabad", "mirobod": "Mirabad", "mirzoulugbek": "Mirzo Ulugbek",
    "mirzaulugbek": "Mirzo Ulugbek", "olmazor": "Olmazor", "almazar": "Olmazor",
    "sergeli": "Sergeli", "sergily": "Sergeli", "shayxontohur": "Shayxontohur",
    "shaykhantakhur": "Shayxontohur", "shaykhontohur": "Shayxontohur",
    "shayxontoxur": "Shayxontohur", "shayhontohur": "Shayxontohur",
    "uchtepa": "Uchtepa", "yakkasaroy": "Yakkasaroy", "yakkasaray": "Yakkasaroy",
    "yashnobod": "Yashnobod", "yashnabad": "Yashnobod",
    "yunusobod": "Yunusobod", "yunusabad": "Yunusobod", "yangihayot": "Yangihayot",
}
ROOMS = ("all", "1", "2", "3", "4+")


def canonical_district(value: Any) -> str | None:
    key = "".join(ch for ch in str(value).lower() if ch.isascii() and ch.isalnum())
    return DISTRICT_ALIASES.get(key)


def validate_source(source: pd.DataFrame, expected_date: str) -> pd.DataFrame:
    """Reject unknown fields, wrong dates, ambiguous keys, and invalid comparable medians."""
    date.fromisoformat(expected_date)
    if not REQUIRED_SOURCE <= set(source) or set(source) - SOURCE_COLUMNS:
        raise ValueError("Unexpected or missing aggregate CSV fields")
    if not (0 < len(source) <= 1000):
        raise ValueError("Unexpected aggregate row count")
    source = source.copy()
    if set(source["date"].astype(str)) != {expected_date}:
        raise ValueError("Source date differs from expected dated snapshot")
    timestamps = pd.to_datetime(source["updated_at"], errors="raise", utc=True)
    if timestamps.isna().any():
        raise ValueError("Source timestamp missing")
    if not (timestamps.dt.tz_convert("Asia/Tashkent").dt.strftime("%Y-%m-%d") == expected_date).all():
        raise ValueError("Source timestamp date differs from declared snapshot date")
    if not set(source["rooms"]) <= set(ROOMS) or not set(source["market"]) <= {"all", "new", "secondary"}:
        raise ValueError("Unexpected rooms or market stratum")
    source["listings"] = pd.to_numeric(source["listings"], errors="raise")
    if not source["listings"].map(lambda n: math.isfinite(n) and n >= 0 and n == int(n)).all():
        raise ValueError("Non-integer, negative or missing aggregate counts")
    if source.duplicated(["scope", "rooms", "market"]).any():
        raise ValueError("Duplicate source stratum")
    comparable = source[(source["scope"] != "city") & (source["market"] == "all")].copy()
    def district_of(row: pd.Series) -> str:
        aliases = {name for name in (canonical_district(row.get(c)) for c in ("scope", "district_uz", "district_en")) if name}
        if len(aliases) != 1:
            raise ValueError("Unrecognized or conflicting external district")
        return aliases.pop()
    comparable["district"] = comparable.apply(district_of, axis=1)
    if comparable.duplicated(["district", "rooms"]).any():
        raise ValueError("Alias collision in comparable external strata")
    for col in ("median_price_usd", "median_usd_per_m2"):
        comparable[col] = pd.to_numeric(comparable[col], errors="coerce")
    return comparable


def prepare_local(local: pd.DataFrame) -> pd.DataFrame:
    """Restrict to apartment-sale rows and publisher's documented comparable numeric bounds."""
    if not set(LOCAL_COLUMNS) <= set(local):
        raise ValueError("Historical partition lacks required fields")
    records = local[LOCAL_COLUMNS].copy()
    if records["property_group_id"].isna().any():
        raise ValueError("Missing historical property group ID")
    records = records[records["property_type"] == "Apartment"].copy()
    records["area"] = pd.to_numeric(records["area"], errors="coerce").astype("float64")
    records["price_usd"] = pd.to_numeric(records["price_usd"], errors="coerce").astype("float64")
    records["ppsqm"] = records["price_usd"] / records["area"]
    # Match UyScan's documented minimum filters where possible; underlying duplicate rules and sources differ.
    records = records[
        records["area"].map(math.isfinite) & records["price_usd"].map(math.isfinite)
        & (records["area"] >= 15) & (records["price_usd"] >= 8000)
        & records["ppsqm"].between(400, 15000, inclusive="both")
    ].copy()
    rooms = pd.to_numeric(records["rooms"], errors="coerce").astype("float64")
    records["room_cell"] = rooms.map(lambda n: str(int(n)) if n in (1, 2, 3) else (
        "4+" if pd.notna(n) and math.isfinite(n) and n >= 4 and n == int(n) else None
    ))
    return records


def compare_partition(local: pd.DataFrame, external: pd.DataFrame, *, min_local_groups: int = 20,
                      min_external_listings: int = 30) -> list[dict[str, Any]]:
    if min_local_groups < 10 or min_external_listings < 10:
        raise ValueError("Refuse comparison of fewer than 10 local groups or external listings")
    local = prepare_local(local)
    results: list[dict[str, Any]] = []
    for row in external.sort_values(["district", "rooms"]).itertuples(index=False):
        cell = local[local["district"] == row.district]
        if row.rooms != "all":
            cell = cell[cell["room_cell"] == row.rooms]
        # One median per historical group; avoid weighting multiple relisted copies.
        grouped = cell.groupby("property_group_id")[["price_usd", "ppsqm"]].median()
        n = len(grouped)
        entry: dict[str, Any] = {
            "district": row.district, "rooms": row.rooms,
            "local_listing_rows": len(cell), "local_property_groups": n,
            "external_listings": int(row.listings),
        }
        if n < min_local_groups or row.listings < min_external_listings:
            entry["status"] = "insufficient_support"
        elif not all(math.isfinite(v) and v > 0 for v in (row.median_price_usd, row.median_usd_per_m2)):
            entry["status"] = "missing_external_median"
        else:
            price = float(grouped["price_usd"].median())
            sqm = float(grouped["ppsqm"].median())
            entry.update({
                "status": "compared",
                "local_median_asking_usd": round(price, 2),
                "external_median_asking_usd": round(float(row.median_price_usd), 2),
                "local_minus_external_asking_pct": round(100 * (price / row.median_price_usd - 1), 2),
                "local_median_asking_usd_per_m2": round(sqm, 2),
                "external_median_asking_usd_per_m2": round(float(row.median_usd_per_m2), 2),
                "local_minus_external_usd_per_m2_pct": round(100 * (sqm / row.median_usd_per_m2 - 1), 2),
            })
        results.append(entry)
    return results


def benchmark(
    train: pd.DataFrame, validation: pd.DataFrame, source: pd.DataFrame, *,
    source_date: str, historical_snapshot_date: str, source_sha256: str,
    min_local_groups: int = 20, min_external_listings: int = 30,
) -> dict[str, Any]:
    if train["property_group_id"].isna().any() or validation["property_group_id"].isna().any():
        raise ValueError("Historical partition contains missing property group IDs")
    if set(train["property_group_id"]) & set(validation["property_group_id"]):
        raise ValueError("Train and validation property groups overlap")
    external = validate_source(source, source_date)
    partitions = {}
    for name, partition in (("train", train), ("validation", validation)):
        rows = compare_partition(partition, external, min_local_groups=min_local_groups,
                                 min_external_listings=min_external_listings)
        partitions[name] = {
            "compared_cells": sum(r["status"] == "compared" for r in rows),
            "unreportable_cells": sum(r["status"] != "compared" for r in rows),
            "local_only_districts": sorted(set(prepare_local(partition)["district"].dropna()) - set(external["district"])),
            "cells": rows,
        }
    return {
        "source": SOURCE_ATTRIBUTION, "source_url": SOURCE_URL, "license": LICENSE_URL,
        "source_date": source_date, "source_sha256": source_sha256,
        "historical_snapshot_date": historical_snapshot_date,
        "source_minus_historical_snapshot_days": (date.fromisoformat(source_date) - date.fromisoformat(historical_snapshot_date)).days,
        "source_aggregate_rows": len(source),
        "scope": "sale apartments, matched district and room stratum, all market types",
        "min_local_property_groups": min_local_groups, "min_external_listings": min_external_listings,
        "local_filter": "area>=15, asking USD>=8000, asking USD/m² between 400 and 15000; one median per property group",
        "limitations": [
            "Historical snapshot date is dataset-build provenance, not every property's publication date.",
            "Publisher source portals, duplicate rules, active-listing criteria and missingness may differ.",
            "City row and market-specific subgroups excluded to avoid geography and market comparability problems.",
            "Room-all and room-specific strata overlap; do not sum listing counts.",
            "Differences are aggregate market/sampling diagnostics, not individual prediction errors, temporal drift proof, or transaction prices.",
            "No test/fresh holdout, training, or model inference performed.",
        ],
        "partitions": partitions,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, required=True)
    parser.add_argument("--validation", type=Path, required=True)
    parser.add_argument("--uyscan", type=Path, required=True)
    parser.add_argument("--source-date", required=True)
    parser.add_argument("--source-sha256", required=True, help="Expected SHA-256 of the exact downloaded aggregate bytes")
    parser.add_argument("--historical-snapshot-date", required=True)
    parser.add_argument("--output", type=Path, required=True, help="New aggregate-only JSON; existing files refused")
    args = parser.parse_args()
    # This task is a historical train/validation check, never a held-out evaluation.
    if args.train.name != "train.parquet" or args.validation.name != "val.parquet":
        parser.error("Only explicitly named historical train.parquet and val.parquet are accepted")
    if args.uyscan.stat().st_size > 250_000:
        parser.error("Aggregate CSV exceeds 250 KB")
    source_bytes = args.uyscan.read_bytes()
    source_hash = hashlib.sha256(source_bytes).hexdigest()
    if source_hash != args.source_sha256.lower():
        parser.error("Aggregate CSV differs from the pinned source SHA-256")
    source = pd.read_csv(io.BytesIO(source_bytes), dtype={"rooms": str, "market": str, "scope": str})
    train = pd.read_parquet(args.train, columns=LOCAL_COLUMNS)
    validation = pd.read_parquet(args.validation, columns=LOCAL_COLUMNS)
    result = benchmark(train, validation, source, source_date=args.source_date,
                       historical_snapshot_date=args.historical_snapshot_date,
                       source_sha256=source_hash)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


if __name__ == "__main__":
    main()
