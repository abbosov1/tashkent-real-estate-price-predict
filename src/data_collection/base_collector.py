"""Base collector with rate limiting, transient retries, and resumable checkpointing."""

from __future__ import annotations

import json
import logging
import time
from abc import ABC, abstractmethod
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.config import RAW_DATA_DIR

logger = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (compatible; TashkentRealEstateResearchPortfolio/1.0; "
    "+https://github.com/abbosov1/tashkent-real-estate-price-prediction)"
)


class AccessRestrictionError(RuntimeError):
    """Raised when a remote source responds with HTTP 401/403/429 access restrictions."""


class BaseCollector(ABC):
    """Abstract polite, resumable collector for legally approved public listing sources."""

    source_name: str

    def __init__(
        self,
        raw_dir: Path = RAW_DATA_DIR,
        min_interval_seconds: float = 1.1,
        timeout_seconds: float = 20.0,
        max_transient_attempts: int = 4,
    ) -> None:
        self.raw_dir = raw_dir
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.min_interval_seconds = max(0.5, min_interval_seconds)
        self.timeout_seconds = timeout_seconds
        self.max_transient_attempts = max_transient_attempts
        self._last_request_ts: float = 0.0

        self.raw_jsonl_path = self.raw_dir / f"{self.source_name}_raw.jsonl"
        self.checkpoint_path = self.raw_dir / f"{self.source_name}_checkpoint.json"

        self.session = requests.Session()
        retry = Retry(
            total=3,
            backoff_factor=1.0,
            status_forcelist=[500, 502, 503, 504],
            allowed_methods=["GET"],
        )
        self.session.mount("https://", HTTPAdapter(max_retries=retry))
        self.session.mount("http://", HTTPAdapter(max_retries=retry))
        self.session.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "ru-RU,ru;q=0.9,uz;q=0.8,en;q=0.7",
            }
        )

    def _respect_rate_limit(self) -> None:
        elapsed = time.monotonic() - self._last_request_ts
        if elapsed < self.min_interval_seconds:
            time.sleep(self.min_interval_seconds - elapsed)

    def fetch_html(self, url: str) -> str:
        """Fetch a public page with polite rate limiting and transient DNS/network retry."""
        last_exc: Exception | None = None
        for attempt in range(1, self.max_transient_attempts + 1):
            self._respect_rate_limit()
            try:
                resp = self.session.get(url, timeout=self.timeout_seconds)
                self._last_request_ts = time.monotonic()
                if resp.status_code in (401, 403, 429):
                    raise AccessRestrictionError(
                        f"[{self.source_name}] Access restricted ({resp.status_code}) on {url}; halting."
                    )
                resp.raise_for_status()
                return resp.text
            except AccessRestrictionError:
                raise
            except requests.RequestException as exc:
                self._last_request_ts = time.monotonic()
                last_exc = exc
                backoff = min(8.0, 1.5**attempt)
                logger.warning(
                    "[%s] Transient error on %s (attempt %d/%d): %s; retrying in %.1fs",
                    self.source_name,
                    url,
                    attempt,
                    self.max_transient_attempts,
                    exc,
                    backoff,
                )
                time.sleep(backoff)
        raise RuntimeError(f"[{self.source_name}] Exhausted retries for {url}") from last_exc

    def load_checkpoint(self) -> dict[str, Any]:
        if self.checkpoint_path.is_file():
            try:
                return json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                logger.warning("[%s] Corrupt checkpoint file; resetting state.", self.source_name)
        return {"completed_urls": [], "seen_ids": [], "updated_at": None}

    def save_checkpoint(self, state: dict[str, Any]) -> None:
        state["updated_at"] = datetime.now(UTC).isoformat()
        self.checkpoint_path.write_text(
            json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def load_existing_raw_records(self) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        if not self.raw_jsonl_path.is_file():
            return records
        with self.raw_jsonl_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
        return records

    def append_sanitized_raw_records(self, records: list[dict[str, Any]]) -> None:
        """Append PII-sanitized raw source records to JSONL snapshot."""
        if not records:
            return
        with self.raw_jsonl_path.open("a", encoding="utf-8") as fh:
            for rec in records:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    @abstractmethod
    def collect(self, max_listings: int = 1500, resume: bool = True) -> list[dict[str, Any]]:
        """Execute resumable collection and return sanitized raw records."""
