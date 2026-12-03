"""Model metadata and performance endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.ml.model_loader import MODEL_NAMES, get_registry

router = APIRouter(prefix="/models", tags=["models"])


@router.get("")
async def get_models_metadata() -> dict[str, Any]:
    """Expose loaded model metadata, schema version, and any load errors."""
    reg = get_registry()
    return {
        "schema_version": reg.feature_schema.get("schema_version"),
        "checksum_verified": reg.checksum_verified,
        "loaded_models": {
            name: reg.models[name].metadata for name in MODEL_NAMES if name in reg.models
        },
        "unavailable_models": reg.load_errors,
    }


@router.get("/performance")
async def get_models_performance() -> dict[str, Any]:
    """Expose real evaluation metrics from metrics.json for loaded models."""
    reg = get_registry()
    return {
        "models": {name: reg.models[name].metrics for name in MODEL_NAMES if name in reg.models},
        "unavailable_models": reg.load_errors,
    }
