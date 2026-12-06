"""Exact-ID, URL, and fingerprint deduplication at collection time."""

from __future__ import annotations

from typing import Any


def deduplicate_collected_records(
    records: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Remove exact source_id, URL, or source_hash duplicates while preserving provenance."""
    unique: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []

    seen_source_ids: set[tuple[str, str]] = set()
    seen_urls: set[str] = set()
    seen_hashes: set[str] = set()

    for rec in records:
        src_id = (str(rec.get("source", "")), str(rec.get("listing_id", "")))
        url = str(rec.get("listing_url", ""))
        shash = str(rec.get("source_hash", ""))

        if src_id in seen_source_ids or url in seen_urls or (shash and shash in seen_hashes):
            dup_copy = dict(rec)
            dup_copy["duplicate_reason"] = (
                "duplicate_source_id"
                if src_id in seen_source_ids
                else ("duplicate_url" if url in seen_urls else "duplicate_source_hash")
            )
            duplicates.append(dup_copy)
            continue

        seen_source_ids.add(src_id)
        if url:
            seen_urls.add(url)
        if shash:
            seen_hashes.add(shash)
        unique.append(rec)

    return unique, duplicates
