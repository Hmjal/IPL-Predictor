"""Repository for prediction history CRUD and recorded-result accuracy."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from app.db.mongo import MongoManager
from app.schemas.predict import PredictionResponse

logger = logging.getLogger(__name__)


class HistoryRepository:
    """Handles persistence and querying of prediction history in MongoDB."""

    def __init__(self, manager: MongoManager | None) -> None:
        self.manager = manager

    def save_prediction(
        self,
        inputs: dict[str, Any],
        response: PredictionResponse,
    ) -> str | None:
        """
        Persist a prediction document. Returns prediction_id on success, or None if
        MongoDB is unavailable (never raises to break prediction endpoints).
        """
        if self.manager is None:
            return None
        col = self.manager.get_predictions_collection()
        if col is None:
            return None

        pred_id = str(uuid.uuid4())
        doc = {
            "prediction_id": pred_id,
            "model_name": response.model_name,
            "model_version": response.model_version,
            "team_a": response.team_a,
            "team_b": response.team_b,
            "team_a_win_probability": response.team_a_win_probability,
            "team_b_win_probability": response.team_b_win_probability,
            "confidence_label": response.confidence_label,
            "inputs": inputs,
            "explanation_summary": response.explainability.plain_language_summary,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "actual_winner": None,
            "is_correct": None,
        }
        try:
            col.insert_one(doc)
            return pred_id
        except Exception as exc:
            logger.warning("Failed to save prediction history (DB unavailable): %s", exc)
            return None

    def list_history(
        self,
        model_name: str | None = None,
        team: str | None = None,
        limit: int = 50,
    ) -> dict[str, Any]:
        """Query prediction history and compute accuracy strictly from recorded outcomes."""
        if self.manager is None:
            return {
                "available": False,
                "message": "MongoDB is not configured.",
                "items": [],
                "recorded_summary": None,
            }
        col = self.manager.get_predictions_collection()
        if col is None:
            return {
                "available": False,
                "message": "MongoDB is unavailable.",
                "items": [],
                "recorded_summary": None,
            }

        query: dict[str, Any] = {}
        if model_name:
            query["model_name"] = model_name
        if team:
            query["$or"] = [{"team_a": team}, {"team_b": team}]

        try:
            cursor = col.find(query, {"_id": 0}).sort("created_at", -1).limit(limit)
            items = list(cursor)

            # Compute accuracy strictly from records that have an actual_winner
            recorded = [it for it in items if it.get("actual_winner") is not None]
            correct = sum(1 for it in recorded if it.get("is_correct") is True)
            recorded_summary = {
                "total_recorded": len(recorded),
                "correct": correct,
                "accuracy": round(correct / len(recorded), 4) if recorded else None,
            }

            return {
                "available": True,
                "message": "ok",
                "items": items,
                "recorded_summary": recorded_summary,
            }
        except Exception as exc:
            logger.warning("MongoDB query failed: %s", exc)
            return {
                "available": False,
                "message": "MongoDB is currently unreachable.",
                "items": [],
                "recorded_summary": None,
            }

    def record_actual_result(self, prediction_id: str, actual_winner: str) -> dict[str, Any] | None:
        """Update a prediction record with the actual match winner."""
        if self.manager is None:
            return None
        col = self.manager.get_predictions_collection()
        if col is None:
            return None

        doc = col.find_one({"prediction_id": prediction_id}, {"_id": 0})
        if doc is None:
            return None

        if actual_winner not in (doc["team_a"], doc["team_b"]):
            raise ValueError("actual_winner must be either team_a or team_b.")

        predicted_winner = (
            doc["team_a"]
            if doc["team_a_win_probability"] >= doc["team_b_win_probability"]
            else doc["team_b"]
        )
        is_correct = predicted_winner == actual_winner
        col.update_one(
            {"prediction_id": prediction_id},
            {"$set": {"actual_winner": actual_winner, "is_correct": is_correct}},
        )
        doc["actual_winner"] = actual_winner
        doc["is_correct"] = is_correct
        return doc
