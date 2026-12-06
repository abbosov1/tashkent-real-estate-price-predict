"""CLI entrypoint for Phase 6 train/validation/test splitting."""

from __future__ import annotations

import json

from src.data.splitter import build_and_save_splits


def main() -> None:
    manifest = build_and_save_splits()
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
