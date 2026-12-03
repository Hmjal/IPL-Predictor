"""Startup model & analytics loader with SHA-256 checksum and schema verification."""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from app.core.errors import ModelUnavailableError

logger = logging.getLogger(__name__)

MODEL_NAMES = ("pre_match", "post_toss", "live_chase")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass
class LoadedModelBundle:
    """In-memory loaded model bundle."""

    name: str
    model: Any
    explain_pipeline: Any
    metrics: dict[str, Any]
    metadata: dict[str, Any]


@dataclass
class ModelRegistry:
    """Holds all loaded models, feature schema, and precomputed analytics in memory."""

    artifacts_dir: Path
    expected_schema_version: str = "1.0.0"
    models: dict[str, LoadedModelBundle] = field(default_factory=dict)
    load_errors: dict[str, str] = field(default_factory=dict)
    feature_schema: dict[str, Any] = field(default_factory=dict)
    checksum_verified: bool = False
    analytics_teams: dict[str, Any] = field(default_factory=dict)
    analytics_h2h: dict[str, Any] = field(default_factory=dict)
    analytics_venues: list[dict[str, Any]] = field(default_factory=list)
    analytics_players: list[dict[str, Any]] = field(default_factory=list)
    historical_matches: pd.DataFrame = field(default_factory=pd.DataFrame)

    def load_all(self) -> None:
        """Load schema, verify checksums, load models, and load precomputed analytics."""
        self.models.clear()
        self.load_errors.clear()
        self.checksum_verified = False

        if not self.artifacts_dir.exists():
            msg = f"Artifacts directory not found: {self.artifacts_dir}"
            logger.warning(msg)
            for name in MODEL_NAMES:
                self.load_errors[name] = msg
            return

        # 1. Verify feature_schema.json
        schema_path = self.artifacts_dir / "feature_schema.json"
        if not schema_path.exists():
            msg = "Missing feature_schema.json"
            logger.warning(msg)
            for name in MODEL_NAMES:
                self.load_errors[name] = msg
            return

        self.feature_schema = json.loads(schema_path.read_text(encoding="utf-8"))
        actual_ver = self.feature_schema.get("schema_version")
        if actual_ver != self.expected_schema_version:
            msg = (
                f"Feature schema version mismatch: expected {self.expected_schema_version}, "
                f"got {actual_ver}"
            )
            logger.error(msg)
            for name in MODEL_NAMES:
                self.load_errors[name] = msg
            return

        # 2. Verify checksums.sha256 if present
        checksum_path = self.artifacts_dir / "checksums.sha256"
        if checksum_path.exists():
            for line in checksum_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                expected_hash, rel = line.split("  ", maxsplit=1)
                target = self.artifacts_dir / rel
                if not target.exists() or _sha256_file(target) != expected_hash:
                    msg = f"Checksum verification failed for {rel}"
                    logger.error(msg)
                    for name in MODEL_NAMES:
                        self.load_errors[name] = msg
                    return
            self.checksum_verified = True

        # 3. Load each model bundle
        for name in MODEL_NAMES:
            m_dir = self.artifacts_dir / name
            try:
                model_path = m_dir / "model.joblib"
                exp_path = m_dir / "explain_pipeline.joblib"
                metrics_path = m_dir / "metrics.json"
                meta_path = m_dir / "metadata.json"
                if not all(p.exists() for p in (model_path, exp_path, metrics_path, meta_path)):
                    self.load_errors[name] = f"Incomplete bundle in {m_dir}"
                    continue

                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                if meta.get("feature_schema_version") != self.expected_schema_version:
                    self.load_errors[name] = (
                        f"Model metadata schema mismatch: {meta.get('feature_schema_version')}"
                    )
                    continue

                self.models[name] = LoadedModelBundle(
                    name=name,
                    model=joblib.load(model_path),
                    explain_pipeline=joblib.load(exp_path),
                    metrics=json.loads(metrics_path.read_text(encoding="utf-8")),
                    metadata=meta,
                )
                logger.info(
                    "Loaded model '%s' (version=%s)",
                    name,
                    meta.get("model_version", "unknown"),
                )
            except Exception as exc:
                self.load_errors[name] = f"Failed to load model '{name}': {exc}"
                logger.exception("Error loading model '%s'", name)

        # 4. Load precomputed analytics into memory
        a_dir = self.artifacts_dir / "analytics"
        if a_dir.exists():
            if (a_dir / "teams.json").exists():
                self.analytics_teams = json.loads(
                    (a_dir / "teams.json").read_text(encoding="utf-8")
                )
            if (a_dir / "head_to_head.json").exists():
                self.analytics_h2h = json.loads(
                    (a_dir / "head_to_head.json").read_text(encoding="utf-8")
                )
            if (a_dir / "venues.json").exists():
                self.analytics_venues = json.loads(
                    (a_dir / "venues.json").read_text(encoding="utf-8")
                )
            if (a_dir / "players.json").exists():
                self.analytics_players = json.loads(
                    (a_dir / "players.json").read_text(encoding="utf-8")
                )
            if (a_dir / "historical_matches.parquet").exists():
                self.historical_matches = pd.read_parquet(a_dir / "historical_matches.parquet")

    def get_model(self, name: str) -> LoadedModelBundle:
        """Return loaded model bundle or raise 503 MODEL_UNAVAILABLE."""
        if name not in self.models:
            reason = self.load_errors.get(name, "Artifact not found")
            raise ModelUnavailableError(model_name=name, reason=reason)
        return self.models[name]


model_registry: ModelRegistry | None = None


def get_registry() -> ModelRegistry:
    """Return global ModelRegistry initialized at startup."""
    if model_registry is None:
        raise ModelUnavailableError(model_name="registry", reason="Registry not initialized")
    return model_registry
