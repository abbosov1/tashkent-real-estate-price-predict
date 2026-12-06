"""CLI entrypoint for Phase 9 hyperparameter optimization."""

from __future__ import annotations

import json

from src.models.hpo import run_hyperparameter_optimization


def main() -> None:
    summary = run_hyperparameter_optimization()
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
