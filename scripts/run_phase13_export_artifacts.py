"""CLI entrypoint for Phase 13 production model artifact export."""

from __future__ import annotations

import json

from src.inference.model_loader import export_production_artifacts


def main() -> None:
    meta = export_production_artifacts()
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
