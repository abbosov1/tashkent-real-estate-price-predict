"""Structured JSON and CSV experiment registry enforcing reproducibility metadata."""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import METADATA_ARTIFACT_DIR, PROJECT_ROOT, RANDOM_SEED


def get_current_git_commit() -> str:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        )
        return res.stdout.strip()
    except Exception:
        return "unknown"


def log_experiment(
    *,
    experiment_id: str,
    phase: str,
    model_name: str,
    dataset_version: str,
    dataset_sha256: str,
    feature_config: str,
    model_params: dict[str, Any],
    validation_methodology: str,
    training_duration_sec: float,
    val_metrics: dict[str, float],
    cv_metrics: dict[str, float] | None = None,
    test_metrics: dict[str, float] | None = None,
    artifact_path: str | None = None,
    random_seed: int = RANDOM_SEED,
    registry_dir: Path = METADATA_ARTIFACT_DIR,
) -> dict[str, Any]:
    """Append or update an experiment entry in experiment_registry.json and .csv."""
    registry_dir.mkdir(parents=True, exist_ok=True)
    json_path = registry_dir / "experiment_registry.json"
    csv_path = registry_dir / "experiment_registry.csv"

    records: list[dict[str, Any]] = []
    if json_path.is_file():
        records = json.loads(json_path.read_text(encoding="utf-8"))

    entry: dict[str, Any] = {
        "experiment_id": experiment_id,
        "phase": phase,
        "model_name": model_name,
        "git_commit": get_current_git_commit(),
        "dataset_version": dataset_version,
        "dataset_sha256": dataset_sha256,
        "feature_config": feature_config,
        "model_params": model_params,
        "random_seed": random_seed,
        "training_date": datetime.now(UTC).isoformat(),
        "validation_methodology": validation_methodology,
        "training_duration_sec": round(training_duration_sec, 4),
        "val_metrics": val_metrics,
        "cv_metrics": cv_metrics,
        "test_metrics": test_metrics,
        "artifact_path": artifact_path,
    }

    # Replace existing entry with same experiment_id for idempotent reruns
    records = [r for r in records if r.get("experiment_id") != experiment_id]
    records.append(entry)
    json_path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")

    # Flatten key metrics into CSV summary
    flat_rows = []
    for r in records:
        vm = r.get("val_metrics") or {}
        tm = r.get("test_metrics") or {}
        flat_rows.append(
            {
                "experiment_id": r["experiment_id"],
                "phase": r["phase"],
                "model_name": r["model_name"],
                "git_commit": r["git_commit"],
                "dataset_version": r["dataset_version"],
                "random_seed": r["random_seed"],
                "training_duration_sec": r["training_duration_sec"],
                "val_mae_usd": vm.get("mae_usd"),
                "val_rmse_usd": vm.get("rmse_usd"),
                "val_r2": vm.get("r2"),
                "val_medae_usd": vm.get("medae_usd"),
                "val_mape_pct": vm.get("mape_pct"),
                "val_within_15pct": vm.get("within_15pct"),
                "test_mae_usd": tm.get("mae_usd"),
                "test_r2": tm.get("r2"),
                "artifact_path": r.get("artifact_path"),
            }
        )
    pd.DataFrame(flat_rows).to_csv(csv_path, index=False)
    return entry
