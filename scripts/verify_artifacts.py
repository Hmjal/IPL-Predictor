"""Verify exported ML artifacts, SHA-256 checksums, schema version, and metadata."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ml.feature_engineering.schema import SCHEMA_VERSION  # noqa: E402

REQUIRED_MODELS = ("pre_match", "post_toss", "live_chase")
REQUIRED_MODEL_FILES = ("model.joblib", "explain_pipeline.joblib", "metrics.json", "metadata.json")
REQUIRED_ANALYTICS_FILES = (
    "analytics/teams.json",
    "analytics/head_to_head.json",
    "analytics/venues.json",
    "analytics/players.json",
    "analytics/historical_matches.parquet",
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_artifacts(artifacts_dir: Path) -> list[str]:
    """Return a list of error strings (empty list means all checks passed)."""
    errors: list[str] = []

    if not artifacts_dir.exists():
        return [f"Artifacts directory does not exist: {artifacts_dir}"]

    schema_path = artifacts_dir / "feature_schema.json"
    if not schema_path.exists():
        errors.append("Missing feature_schema.json")
    else:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        if schema.get("schema_version") != SCHEMA_VERSION:
            errors.append(
                f"Schema version mismatch: expected {SCHEMA_VERSION}, "
                f"got {schema.get('schema_version')}"
            )

    for model_name in REQUIRED_MODELS:
        m_dir = artifacts_dir / model_name
        for fname in REQUIRED_MODEL_FILES:
            fpath = m_dir / fname
            if not fpath.exists():
                errors.append(f"Missing {model_name}/{fname}")
        meta_path = m_dir / "metadata.json"
        if meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if meta.get("feature_schema_version") != SCHEMA_VERSION:
                errors.append(
                    f"{model_name}/metadata.json schema mismatch: "
                    f"{meta.get('feature_schema_version')} != {SCHEMA_VERSION}"
                )

    for rel in REQUIRED_ANALYTICS_FILES:
        if not (artifacts_dir / rel).exists():
            errors.append(f"Missing analytics file: {rel}")

    checksum_path = artifacts_dir / "checksums.sha256"
    if not checksum_path.exists():
        errors.append("Missing checksums.sha256")
    else:
        for line in checksum_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            expected_hash, rel_path = line.split("  ", maxsplit=1)
            target = artifacts_dir / rel_path
            if not target.exists():
                errors.append(f"Checksum target missing: {rel_path}")
            else:
                actual_hash = sha256_file(target)
                if actual_hash != expected_hash:
                    errors.append(f"SHA-256 mismatch for {rel_path}")

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify ml/artifacts/ integrity.")
    parser.add_argument(
        "--artifacts-dir",
        type=Path,
        default=REPO_ROOT / "ml" / "artifacts",
        help="Path to artifacts directory.",
    )
    args = parser.parse_args()

    errors = verify_artifacts(args.artifacts_dir)
    if errors:
        print("Artifact verification FAILED:")
        for err in errors:
            print(f"  - {err}")
        sys.exit(1)

    print(f"Artifact verification PASSED for {args.artifacts_dir}")


if __name__ == "__main__":
    main()
