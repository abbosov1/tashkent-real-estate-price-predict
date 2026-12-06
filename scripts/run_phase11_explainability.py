"""CLI entrypoint for Phase 11 feature importance and TreeSHAP explainability."""

from __future__ import annotations

import json

from src.models.explainability import run_explainability_analysis


def main() -> None:
    summary = run_explainability_analysis()
    print(json.dumps(summary["permutation_importance_primary_features"], indent=2))


if __name__ == "__main__":
    main()
