"""End-to-end collection pipeline orchestrator producing raw, validated, and rejected datasets."""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import DATA_REPORTS_DIR, INTERIM_DATA_DIR, RAW_DATA_DIR
from src.data_collection.deduplicator import deduplicate_collected_records
from src.data_collection.fx_rates import fetch_cbu_usd_uzs_rate
from src.data_collection.parser import normalize_etagi_record, normalize_realt24_record
from src.data_collection.source_etagi import EtagiCollector
from src.data_collection.source_realt24 import Realt24Collector
from src.data_collection.validators import REQUIRED_SCHEMA_FIELDS, validate_collected_record

logger = logging.getLogger(__name__)


def compute_file_sha256(filepath: Path) -> str:
    h = hashlib.sha256()
    with filepath.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_collection_pipeline(
    raw_dir: Path = RAW_DATA_DIR,
    interim_dir: Path = INTERIM_DATA_DIR,
    reports_dir: Path = DATA_REPORTS_DIR,
    max_realt24: int = 800,
    max_etagi: int = 4200,
    resume: bool = True,
) -> dict[str, Any]:
    """Run polite resumable collection, normalize, validate, deduplicate, and persist Parquet."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    interim_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    started_at = datetime.now(UTC).isoformat()
    fx_record = fetch_cbu_usd_uzs_rate()

    realt24_collector = Realt24Collector(raw_dir=raw_dir)
    etagi_collector = EtagiCollector(raw_dir=raw_dir)

    raw_realt24 = realt24_collector.collect(max_listings=max_realt24, resume=resume)
    raw_etagi = etagi_collector.collect(max_listings=max_etagi, resume=resume)

    normalized_all: list[dict[str, Any]] = []
    for r_item in raw_realt24:
        normalized_all.append(normalize_realt24_record(r_item, usd_to_uzs_rate=fx_record.rate))
    for e_item in raw_etagi:
        normalized_all.append(normalize_etagi_record(e_item, usd_to_uzs_rate=fx_record.rate))

    unique_records, duplicate_records = deduplicate_collected_records(normalized_all)

    valid_records: list[dict[str, Any]] = []
    rejected_records: list[dict[str, Any]] = []
    rejection_reason_counts: dict[str, int] = {}

    for rec in unique_records:
        ok, reasons = validate_collected_record(rec)
        if ok:
            valid_records.append(rec)
        else:
            rej = dict(rec)
            rej["rejection_reasons"] = ";".join(reasons)
            rejected_records.append(rej)
            for reason in reasons:
                rejection_reason_counts[reason] = rejection_reason_counts.get(reason, 0) + 1

    valid_df = pd.DataFrame(valid_records, columns=list(REQUIRED_SCHEMA_FIELDS))
    # Enforce nullable integer types where appropriate so nulls never coerce to 0 or float inaccuracies
    for int_col in ("rooms", "floor", "total_floors"):
        valid_df[int_col] = pd.to_numeric(valid_df[int_col], errors="coerce").astype("Int64")
    for float_col in ("price", "price_usd", "price_uzs", "area", "latitude", "longitude"):
        valid_df[float_col] = pd.to_numeric(valid_df[float_col], errors="coerce").astype("float64")

    valid_parquet_path = interim_dir / "collected_listings.parquet"
    valid_df.to_parquet(valid_parquet_path, index=False)

    rejected_parquet_path = interim_dir / "collection_rejected_listings.parquet"
    if rejected_records:
        pd.DataFrame(rejected_records).to_parquet(rejected_parquet_path, index=False)

    finished_at = datetime.now(UTC).isoformat()

    missing_stats = {
        col: {
            "missing_count": int(valid_df[col].isna().sum()),
            "missing_pct": round(float(valid_df[col].isna().mean() * 100.0), 2) if len(valid_df) else 0.0,
        }
        for col in REQUIRED_SCHEMA_FIELDS
    }

    source_dist = (
        {str(k): int(v) for k, v in valid_df["source"].value_counts().to_dict().items()}
        if len(valid_df)
        else {}
    )
    district_dist = (
        {str(k): int(v) for k, v in valid_df["district"].value_counts().to_dict().items()}
        if len(valid_df)
        else {}
    )

    summary: dict[str, Any] = {
        "collection_started_at": started_at,
        "collection_finished_at": finished_at,
        "exchange_rate": {
            "usd_to_uzs": fx_record.rate,
            "official_date": fx_record.official_date,
            "source_url": fx_record.source_url,
            "fetched_at": fx_record.fetched_at,
        },
        "total_raw_retrieved": len(normalized_all),
        "raw_by_source": {
            "realt24": len(raw_realt24),
            "etagi": len(raw_etagi),
        },
        "exact_duplicates_removed": len(duplicate_records),
        "valid_records": len(valid_df),
        "rejected_records": len(rejected_records),
        "rejection_reason_counts": rejection_reason_counts,
        "source_distribution_valid": source_dist,
        "district_distribution_valid": district_dist,
        "missing_field_statistics": missing_stats,
        "output_parquet": str(valid_parquet_path.relative_to(valid_parquet_path.parents[2])),
        "output_sha256": compute_file_sha256(valid_parquet_path),
    }

    summary_path = reports_dir / "collection_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(
        "Collection complete: raw=%d, duplicates=%d, valid=%d, rejected=%d",
        len(normalized_all),
        len(duplicate_records),
        len(valid_df),
        len(rejected_records),
    )
    return summary
