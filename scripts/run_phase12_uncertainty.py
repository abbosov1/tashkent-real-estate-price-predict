"""CLI entrypoint for Phase 12 conformal prediction interval calibration and reliability audit."""

from __future__ import annotations

import json

from src.models.uncertainty import run_uncertainty_calibration_and_audit


def main() -> None:
    summary = run_uncertainty_calibration_and_audit()
    print(
        json.dumps(
            {
                "cov_80": summary["test_marginal_coverage_80_pct"],
                "cov_90": summary["test_marginal_coverage_90_pct"],
                "median_width_80_usd": summary["median_width_80_usd"],
                "median_width_90_usd": summary["median_width_90_usd"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
