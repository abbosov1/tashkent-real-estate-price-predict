"""CLI entrypoint for Phase 3 data quality audit and cleaning."""

from __future__ import annotations

import json
import logging

from src.data.cleaner import run_cleaning_pipeline


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    audit = run_cleaning_pipeline()
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
