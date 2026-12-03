"""Player analytics and historical matches endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query

from app.ml.model_loader import get_registry
from app.services.analytics_service import list_historical_matches, list_players

router = APIRouter(tags=["players & matches"])


@router.get("/players")
async def get_players(
    search: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    """List precomputed player batting/bowling statistics."""
    return {"players": list_players(get_registry(), search=search, limit=limit)}


@router.get("/matches")
async def get_historical_matches(
    season: int | None = Query(default=None, ge=2008, le=2030),
    team: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    """List paginated canonical historical matches."""
    return list_historical_matches(
        get_registry(), season=season, team=team, limit=limit, offset=offset
    )
