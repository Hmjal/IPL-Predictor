"""Team, head-to-head, and venue analytics endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query

from app.core.errors import AppError
from app.ml.model_loader import get_registry
from app.schemas.common import TeamLiteral
from app.services.analytics_service import get_head_to_head, list_teams, list_venues

router = APIRouter(tags=["teams & venues"])


@router.get("/teams")
async def get_teams() -> dict[str, Any]:
    """List all canonical IPL franchises and their precomputed stats."""
    return {"teams": list_teams(get_registry())}


@router.get("/teams/head-to-head")
async def get_h2h(
    team_a: TeamLiteral = Query(...),
    team_b: TeamLiteral = Query(...),
) -> dict[str, Any]:
    """Return historical head-to-head record between two teams."""
    if team_a == team_b:
        raise AppError(
            code="INVALID_TEAMS",
            message="team_a and team_b must be different franchises.",
            status_code=422,
        )
    return get_head_to_head(get_registry(), team_a, team_b)


@router.get("/venues")
async def get_venues() -> dict[str, Any]:
    """List precomputed venue statistics."""
    return {"venues": list_venues(get_registry())}
