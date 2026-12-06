"""CLI entrypoint for Phase 5 modeling dataset generation."""

from __future__ import annotations

import json

from src.data.dataset_builder import build_modeling_dataset


def main() -> None:
    manifest = build_modeling_dataset()
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
