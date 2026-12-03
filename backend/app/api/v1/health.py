"""Health check endpoint."""

from datetime import datetime, timezone

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import settings
from app.ml import model_loader
from app.ml.model_loader import MODEL_NAMES

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Structured health check response."""

    status: str
    service: str
    version: str
    environment: str
    models_loaded: list[str]
    models_missing: list[str]
    timestamp: str


@router.get("/health", response_model=HealthResponse)
async def get_health() -> HealthResponse:
    """Return service health status and loaded model summary."""
    reg = model_loader.model_registry
    loaded = list(reg.models.keys()) if reg else []
    missing = [m for m in MODEL_NAMES if m not in loaded]
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        models_loaded=loaded,
        models_missing=missing,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
