"""Prediction endpoints under /api/v1/predict."""

from __future__ import annotations

from fastapi import APIRouter

from app.db.history_repo import HistoryRepository
from app.db.mongo import get_mongo_manager
from app.ml.model_loader import get_registry
from app.schemas.predict import (
    LiveChaseRequest,
    PostTossRequest,
    PredictionResponse,
    PreMatchRequest,
)
from app.services.prediction_service import (
    predict_live_chase,
    predict_post_toss,
    predict_pre_match,
)

router = APIRouter(prefix="/predict", tags=["predictions"])


def _persist_prediction(inputs: dict, resp: PredictionResponse) -> PredictionResponse:
    repo = HistoryRepository(get_mongo_manager())
    pred_id = repo.save_prediction(inputs=inputs, response=resp)
    if pred_id is not None:
        resp.prediction_id = pred_id
        resp.history_saved = True
    return resp


@router.post("/pre-match", response_model=PredictionResponse)
async def post_pre_match_prediction(payload: PreMatchRequest) -> PredictionResponse:
    """Predict pre-match win probabilities with SHAP family attributions."""
    resp = predict_pre_match(payload, get_registry())
    return _persist_prediction(payload.model_dump(), resp)


@router.post("/post-toss", response_model=PredictionResponse)
async def post_toss_prediction(payload: PostTossRequest) -> PredictionResponse:
    """Predict post-toss win probabilities with SHAP family attributions."""
    resp = predict_post_toss(payload, get_registry())
    return _persist_prediction(payload.model_dump(), resp)


@router.post("/live", response_model=PredictionResponse)
async def post_live_chase_prediction(payload: LiveChaseRequest) -> PredictionResponse:
    """Predict live second-innings chase win probabilities."""
    resp = predict_live_chase(payload, get_registry())
    return _persist_prediction(payload.model_dump(), resp)
