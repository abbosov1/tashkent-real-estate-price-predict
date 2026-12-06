"""Resumable collector for Tashkent Etagi public residential catalog."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from src.config import RAW_DATA_DIR
from src.data_collection.base_collector import AccessRestrictionError, BaseCollector
from src.data_collection.parser import parse_etagi_catalog_html

logger = logging.getLogger(__name__)

ETAGI_CATALOGS: tuple[tuple[str, str, int], ...] = (
    ("https://tashkent.etagi.com/realty/", "/realty/", 122),
    ("https://tashkent.etagi.com/realty_out/", "/realty_out/", 5),
)


class EtagiCollector(BaseCollector):
    """Collect public Tashkent residential listings from tashkent.etagi.com SSR catalog."""

    source_name = "etagi"

    def __init__(
        self,
        raw_dir: Path = RAW_DATA_DIR,
        min_interval_seconds: float = 1.05,
        timeout_seconds: float = 28.0,
    ) -> None:
        super().__init__(
            raw_dir=raw_dir,
            min_interval_seconds=min_interval_seconds,
            timeout_seconds=timeout_seconds,
        )

    def collect(self, max_listings: int = 4200, resume: bool = True) -> list[dict[str, Any]]:
        if not resume:
            self.raw_jsonl_path.unlink(missing_ok=True)
            self.checkpoint_path.unlink(missing_ok=True)

        existing = self.load_existing_raw_records()
        state = self.load_checkpoint()
        completed_urls: set[str] = set(state.get("completed_urls", []))
        seen_ids: set[str] = {str(r.get("object_id")) for r in existing if r.get("object_id")}
        seen_ids.update(str(x) for x in state.get("seen_ids", []))

        all_records = list(existing)
        if len(all_records) >= max_listings:
            logger.info("[etagi] Already have %d >= %d records; skipping network.", len(all_records), max_listings)
            return all_records

        for base_url, route_prefix, max_pages in ETAGI_CATALOGS:
            consecutive_empty = 0
            for page in range(1, max_pages + 1):
                if len(all_records) >= max_listings:
                    break
                page_url = base_url if page == 1 else f"{base_url}?page={page}"
                if page_url in completed_urls:
                    continue

                try:
                    html = self.fetch_html(page_url)
                except AccessRestrictionError as exc:
                    logger.error("%s", exc)
                    return all_records
                except Exception as exc:
                    logger.warning("[etagi] Skipping failed page %s: %s", page_url, exc)
                    consecutive_empty += 1
                    if consecutive_empty >= 3:
                        break
                    continue

                now_iso = datetime.now(UTC).isoformat()
                items = parse_etagi_catalog_html(
                    html,
                    collected_at=now_iso,
                    route_prefix=route_prefix,
                )
                new_batch: list[dict[str, Any]] = []
                for item in items:
                    oid = str(item.get("object_id") or "")
                    if oid and oid not in seen_ids:
                        seen_ids.add(oid)
                        new_batch.append(item)

                if not new_batch:
                    consecutive_empty += 1
                else:
                    consecutive_empty = 0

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
                    "[etagi] %s -> +%d new (total=%d, page %d/%d)",
                    page_url,
                    len(new_batch),
                    len(all_records),
                    page,
                    max_pages,
                )

                if consecutive_empty >= 2:
                    break

        return all_records
