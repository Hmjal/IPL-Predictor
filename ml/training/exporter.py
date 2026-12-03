"""Export trained models, metrics, metadata, schemas, and SHA-256 checksums."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn

from ml.feature_engineering.schema import FEATURE_SCHEMA, SCHEMA_VERSION


def compute_sha256(file_path: Path) -> str:
    """Compute hex SHA-256 digest of a file."""
    h = hashlib.sha256()
    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def get_git_commit(repo_root: Path | None = None) -> str:
    """Return current short git commit hash or 'unknown'."""
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(repo_root) if repo_root else None,
            stderr=subprocess.DEVNULL,
        )
        return out.decode("utf-8").strip()
    except Exception:
        return "unknown"


def export_model_bundle(
    model_name: str,
    production_model: Any,
    production_raw_pipeline: Any,
    metrics_payload: dict[str, Any],
    data_range: dict[str, Any],
    n_matches: int,
    output_dir: Path,
    model_version: str = "1.0.0",
    random_seed: int = 42,
) -> Path:
    """Save a model bundle (model, raw pipeline for SHAP, metrics, metadata)."""
    model_dir = output_dir / model_name
    model_dir.mkdir(parents=True, exist_ok=True)

    joblib.dump(production_model, model_dir / "model.joblib", compress=3)
    joblib.dump(production_raw_pipeline, model_dir / "explain_pipeline.joblib", compress=3)

    (model_dir / "metrics.json").write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")

    metadata = {
        "model_name": model_name,
        "model_version": model_version,
        "feature_schema_version": SCHEMA_VERSION,
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "data_range": data_range,
        "n_matches": int(n_matches),
        "git_commit": get_git_commit(),
        "random_seed": random_seed,
        "refit_on_train_plus_val": True,
        "test_metrics_source": "earlier_train_only_fit_on_untouched_test",
        "library_versions": {
            "scikit_learn": sklearn.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "joblib": joblib.__version__,
        },
    }
    (model_dir / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return model_dir


def write_artifact_manifest(artifacts_dir: Path) -> Path:
    """Write feature_schema.json and checksums.sha256 for all exported artifacts."""
    (artifacts_dir / "feature_schema.json").write_text(
        json.dumps(FEATURE_SCHEMA, indent=2), encoding="utf-8"
    )
    checksum_lines: list[str] = []
    for path in sorted(artifacts_dir.rglob("*")):
        if path.is_file() and path.name != "checksums.sha256" and path.name != ".gitkeep":
            rel = path.relative_to(artifacts_dir).as_posix()
            checksum_lines.append(f"{compute_sha256(path)}  {rel}")

    checksum_path = artifacts_dir / "checksums.sha256"
    checksum_path.write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    return checksum_path
