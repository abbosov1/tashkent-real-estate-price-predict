"""Versioned artifact serialization and SHA-256 verified model loading."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from src.config import ARTIFACTS_DIR, DATA_REPORTS_DIR, PROCESSED_DATA_DIR, RANDOM_SEED
from src.data.dataset_builder import MODEL_FEATURES, TARGET_COLUMN
from src.data_collection.fx_rates import fetch_cbu_usd_uzs_rate
from src.models.advanced import CatBoostNativeLogRegressor
from src.models.evaluation import instantiate_tuned_model
from src.models.registry import get_current_git_commit
from src.models.uncertainty import CalibratedUncertaintyPredictor


class UntrustedArtifactError(RuntimeError):
    """Raised when an artifact path or SHA-256 checksum fails security verification."""


@dataclass
class LoadedArtifactBundle:
    model: Any
    uncertainty: CalibratedUncertaintyPredictor
    metadata: dict[str, Any]


def _file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _verify_safe_subpath(root: Path, candidate: Path) -> Path:
    resolved_root = root.resolve()
    resolved_target = candidate.resolve()
    if resolved_root not in resolved_target.parents and resolved_target != resolved_root:
        raise UntrustedArtifactError("Refusing to load artifact outside allowlisted artifacts directory.")
    if not resolved_target.is_file():
        raise FileNotFoundError(f"Missing required model artifact: {resolved_target.name}")
    return resolved_target


def export_production_artifacts(
    artifacts_dir: Path = ARTIFACTS_DIR,
    train_parquet: Path = PROCESSED_DATA_DIR / "train.parquet",
    val_parquet: Path = PROCESSED_DATA_DIR / "val.parquet",
    schema_json: Path = DATA_REPORTS_DIR / "modeling_dataset_schema.json",
    hpo_json: Path = DATA_REPORTS_DIR / "hpo_summary.json",
    eval_json: Path = DATA_REPORTS_DIR / "final_test_evaluation.json",
    unc_json: Path = DATA_REPORTS_DIR / "uncertainty_summary.json",
    model_version: str = "1.1.0",
) -> dict[str, Any]:
    """Train & serialize versioned champion model, preprocessor, conformal calibrator, and SHA-256 manifest."""
    models_dir = artifacts_dir / "models"
    preproc_dir = artifacts_dir / "preprocessing"
    meta_dir = artifacts_dir / "metadata"
    for d in (models_dir, preproc_dir, meta_dir):
        d.mkdir(parents=True, exist_ok=True)

    train_df = pd.read_parquet(train_parquet)
    val_df = pd.read_parquet(val_parquet)
    schema = json.loads(schema_json.read_text(encoding="utf-8"))
    hpo = json.loads(hpo_json.read_text(encoding="utf-8"))
    ev = json.loads(eval_json.read_text(encoding="utf-8"))
    unc_summary = json.loads(unc_json.read_text(encoding="utf-8"))
    fx = fetch_cbu_usd_uzs_rate()

    champ_family = hpo["selected_champion_family"]
    champ_params = hpo["selected_champion_params"]

    champion = instantiate_tuned_model(champ_family, champ_params, seed=RANDOM_SEED)
    champion.fit(train_df[list(MODEL_FEATURES)], train_df[TARGET_COLUMN].to_numpy(dtype=float))

    calibrator = CalibratedUncertaintyPredictor(random_seed=RANDOM_SEED)
    calibrator.fit_from_train_and_calibration(champion, train_df=train_df, cal_df=val_df)

    # Extract fitted feature engineer for standalone preprocessing artifact inspection
    fe_obj = champion.fe_ if isinstance(champion, CatBoostNativeLogRegressor) else champion.pipeline_.named_steps["fe"]

    model_rel = f"models/champion_model_v{model_version}.joblib"
    unc_rel = f"models/uncertainty_calibrator_v{model_version}.joblib"
    fe_rel = f"preprocessing/feature_engineer_v{model_version}.joblib"

    model_path = artifacts_dir / model_rel
    unc_path = artifacts_dir / unc_rel
    fe_path = artifacts_dir / fe_rel

    joblib.dump(champion, model_path, compress=3)
    joblib.dump(calibrator, unc_path, compress=3)
    joblib.dump(fe_obj, fe_path, compress=3)

    metadata: dict[str, Any] = {
        "model_version": model_version,
        "model_name": f"{champ_family} (Tuned)",
        "model_family": champ_family,
        "hyperparameters": champ_params,
        "exported_at": datetime.now(UTC).isoformat(),
        "git_commit": get_current_git_commit(),
        "random_seed": RANDOM_SEED,
        "dataset_version": schema["dataset_version"],
        "training_dataset_sha256": schema["sha256"],
        "train_rows": len(train_df),
        "calibration_rows": len(val_df),
        "feature_order": list(MODEL_FEATURES),
        "supported_districts": schema["features"]["supported_districts"],
        "supported_building_types": schema["features"]["supported_building_types"],
        "supported_property_types": schema["features"]["supported_property_types"],
        "supported_conditions": schema["features"]["supported_conditions"],
        "exchange_rate": {
            "usd_to_uzs": fx.rate,
            "official_date": fx.official_date,
            "source": "Central Bank of Uzbekistan",
        },
        "validation_metrics": ev["val_metrics"],
        "test_metrics": ev["test_metrics"],
        "uncertainty_calibration": {
            "methodology": unc_summary["methodology"],
            "test_coverage_80_pct": unc_summary["test_marginal_coverage_80_pct"],
            "test_coverage_90_pct": unc_summary["test_marginal_coverage_90_pct"],
            "median_width_80_usd": unc_summary["median_width_80_usd"],
            "median_width_90_usd": unc_summary["median_width_90_usd"],
        },
        "artifacts": {
            "model_relpath": model_rel,
            "model_sha256": _file_sha256(model_path),
            "uncertainty_relpath": unc_rel,
            "uncertainty_sha256": _file_sha256(unc_path),
            "preprocessor_relpath": fe_rel,
            "preprocessor_sha256": _file_sha256(fe_path),
        },
    }

    meta_path = meta_dir / "model_metadata.json"
    meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    return metadata


def load_verified_artifact_bundle(artifacts_dir: Path = ARTIFACTS_DIR) -> LoadedArtifactBundle:
    """Verify SHA-256 checksums and path confinement before loading serialized model bundle."""
    meta_path = _verify_safe_subpath(artifacts_dir, artifacts_dir / "metadata" / "model_metadata.json")
    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    art_info = metadata.get("artifacts")
    if not isinstance(art_info, dict):
        raise UntrustedArtifactError("Malformed artifact manifest: missing 'artifacts' checksum block.")

    model_path = _verify_safe_subpath(artifacts_dir, artifacts_dir / str(art_info["model_relpath"]))
    unc_path = _verify_safe_subpath(artifacts_dir, artifacts_dir / str(art_info["uncertainty_relpath"]))

    actual_model_sha = _file_sha256(model_path)
    if actual_model_sha != art_info.get("model_sha256"):
        raise UntrustedArtifactError("Model artifact SHA-256 checksum mismatch; refusing to deserialize.")

    actual_unc_sha = _file_sha256(unc_path)
    if actual_unc_sha != art_info.get("uncertainty_sha256"):
        raise UntrustedArtifactError("Uncertainty artifact SHA-256 checksum mismatch; refusing to deserialize.")

    model = joblib.load(model_path)
    uncertainty = joblib.load(unc_path)
    return LoadedArtifactBundle(model=model, uncertainty=uncertainty, metadata=metadata)
