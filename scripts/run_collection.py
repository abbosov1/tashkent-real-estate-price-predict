"""CLI entrypoint for Phase 2 data collection pipeline."""

from __future__ import annotations

import argparse
import json
import logging

from src.data_collection.pipeline import run_collection_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Tashkent real estate data collection.")
    parser.add_argument("--max-realt24", type=int, default=800)
    parser.add_argument("--max-etagi", type=int, default=4200)
    parser.add_argument("--no-resume", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    summary = run_collection_pipeline(
        max_realt24=args.max_realt24,
        max_etagi=args.max_etagi,
        resume=not args.no_resume,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
