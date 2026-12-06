"""Resumable collector for Realt24.uz Tashkent residential sale catalog."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from src.config import RAW_DATA_DIR
from src.data_collection.base_collector import AccessRestrictionError, BaseCollector
from src.data_collection.parser import parse_realt24_catalog_html

logger = logging.getLogger(__name__)

REALT24_CATEGORIES: tuple[str, ...] = (
    "https://realt24.uz/ru/tashkent/kupit/kvartiry/",
    "https://realt24.uz/ru/tashkent/kupit/doma-i-kottedzhi/",
    "https://realt24.uz/ru/tashkent/kupit/taunhausy/",
)


class Realt24Collector(BaseCollector):
    """Collect public Tashkent residential sale listings from Realt24.uz (`Allow: /*?page=*$`)."""

    source_name = "realt24"

    def __init__(
        self,
        raw_dir: Path = RAW_DATA_DIR,
        min_interval_seconds: float = 1.0,
        timeout_seconds: float = 25.0,
    ) -> None:
        super().__init__(
            raw_dir=raw_dir,
            min_interval_seconds=min_interval_seconds,
            timeout_seconds=timeout_seconds,
        )

    def collect(self, max_listings: int = 800, resume: bool = True) -> list[dict[str, Any]]:
        if not resume:
            self.raw_jsonl_path.unlink(missing_ok=True)
            self.checkpoint_path.unlink(missing_ok=True)

        existing = self.load_existing_raw_records()
        state = self.load_checkpoint()
        completed_urls: set[str] = set(state.get("completed_urls", []))
        seen_ids: set[str] = {str(r.get("id")) for r in existing if r.get("id")}
        seen_ids.update(str(x) for x in state.get("seen_ids", []))

        all_records = list(existing)
        if len(all_records) >= max_listings:
            logger.info("[realt24] Already have %d >= %d records; skipping network.", len(all_records), max_listings)
            return all_records

        for base_url in REALT24_CATEGORIES:
            page = 1
            total_pages = 1
            while page <= total_pages and len(all_records) < max_listings:
                page_url = base_url if page == 1 else f"{base_url}?page={page}"
                if page_url in completed_urls and page > 1:
                    page += 1
                    continue

                try:
                    html = self.fetch_html(page_url)
                except AccessRestrictionError as exc:
                    logger.error("%s", exc)
                    return all_records
                except Exception as exc:
                    logger.warning("[realt24] Skipping failed page %s: %s", page_url, exc)
                    page += 1
                    continue

                now_iso = datetime.now(UTC).isoformat()
                items, meta = parse_realt24_catalog_html(html, collected_at=now_iso)
                if meta.get("totalPages"):
                    total_pages = min(int(meta["totalPages"]), 60)

                new_batch: list[dict[str, Any]] = []
                for item in items:
                    iid = str(item.get("id") or "")
                    if iid and iid not in seen_ids:
                        seen_ids.add(iid)
                        new_batch.append(item)

                self.append_sanitized_raw_records(new_batch)
                all_records.extend(new_batch)
                completed_urls.add(page_url)
                self.save_checkpoint(
                    {
                        "completed_urls": sorted(completed_urls),
                        "seen_ids": sorted(seen_ids),
                    }
                )
                logger.info(
                    "[realt24] %s -> +%d new (total=%d, page %d/%d)",
                    page_url,
                    len(new_batch),
                    len(all_records),
                    page,
                    total_pages,
                )

                if not items:
                    break
                page += 1

        return all_records
