"""Prediction history endpoints backed by MongoDB with graceful fallback."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query
from pydantic import BaseModel

from app.core.errors import AppError
from app.db.history_repo import HistoryRepository
from app.db.mongo import get_mongo_manager
from app.schemas.common import TeamLiteral

router = APIRouter(prefix="/history", tags=["history"])


class RecordResultPayload(BaseModel):
    """Payload to record the actual winner of a predicted match."""

    actual_winner: TeamLiteral


@router.get("")
async def get_prediction_history(
    model_name: str | None = Query(default=None),
    team: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> dict[str, Any]:
    """Return prediction history, filters, and accuracy from recorded results."""
    repo = HistoryRepository(get_mongo_manager())
    return repo.list_history(model_name=model_name, team=team, limit=limit)


@router.patch("/{prediction_id}/result")
async def update_prediction_result(
    prediction_id: str,
    payload: RecordResultPayload,
) -> dict[str, Any]:
    """Record the actual match winner for an existing prediction."""
    repo = HistoryRepository(get_mongo_manager())
    try:
        updated = repo.record_actual_result(prediction_id, payload.actual_winner)
    except ValueError as exc:
        raise AppError(
            code="INVALID_RESULT_WINNER",
            message=str(exc),
            status_code=422,
        ) from exc
    except Exception as exc:
        raise AppError(
            code="DB_UNAVAILABLE",
            message="MongoDB is unavailable; cannot update prediction result.",
            status_code=503,
        ) from exc

    if updated is None:
        raise AppError(
            code="PREDICTION_NOT_FOUND",
            message=f"Prediction '{prediction_id}' not found or DB unavailable.",
            status_code=404,
        )
    return updated
