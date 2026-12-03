"""Phase 9 tests: MongoDB history persistence, result updates, and graceful DB-down fallback."""

from __future__ import annotations

from pathlib import Path

import mongomock
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db import mongo
from app.db.mongo import MongoManager
from app.main import app
from tests.test_api import _build_tiny_fixture_artifacts


def test_prediction_saved_and_result_updated_with_mongomock(tmp_path: Path, monkeypatch) -> None:
    _build_tiny_fixture_artifacts(tmp_path)
    monkeypatch.setattr(settings, "model_artifacts_dir", tmp_path)

    mock_client = mongomock.MongoClient()

    class _MockManager(MongoManager):
        def connect(self) -> None:
            self.client = mock_client

    with TestClient(app) as client:
        mgr = _MockManager(uri="mongodb://mock", db_name="ipl_test")
        mgr.connect()
        monkeypatch.setattr(mongo, "mongo_manager", mgr)

        # 1. Make prediction -> saved to history
        pred = client.post(
            "/api/v1/predict/pre-match",
            json={
                "team1": "Mumbai Indians",
                "team2": "Chennai Super Kings",
                "venue": "Wankhede Stadium, Mumbai",
            },
        )
        assert pred.status_code == 200
        pred_data = pred.json()
        assert pred_data["history_saved"] is True
        pred_id = pred_data["prediction_id"]
        assert pred_id is not None

        # 2. Appears in GET /api/v1/history
        hist = client.get("/api/v1/history")
        assert hist.status_code == 200
        hdata = hist.json()
        assert hdata["available"] is True
        assert len(hdata["items"]) == 1
        assert hdata["recorded_summary"]["total_recorded"] == 0

        # 3. Record actual winner -> accuracy updates
        upd = client.patch(
            f"/api/v1/history/{pred_id}/result",
            json={"actual_winner": "Mumbai Indians"},
        )
        assert upd.status_code == 200
        assert upd.json()["actual_winner"] == "Mumbai Indians"

        hist2 = client.get("/api/v1/history")
        assert hist2.json()["recorded_summary"]["total_recorded"] == 1


def test_predictions_still_work_when_mongodb_is_down(tmp_path: Path, monkeypatch) -> None:
    _build_tiny_fixture_artifacts(tmp_path)
    monkeypatch.setattr(settings, "model_artifacts_dir", tmp_path)

    with TestClient(app) as client:
        monkeypatch.setattr(mongo, "mongo_manager", None)

        pred = client.post(
            "/api/v1/predict/pre-match",
            json={
                "team1": "Mumbai Indians",
                "team2": "Chennai Super Kings",
                "venue": "Wankhede Stadium, Mumbai",
            },
        )
        assert pred.status_code == 200
        assert pred.json()["history_saved"] is False

        hist = client.get("/api/v1/history")
        assert hist.status_code == 200
        assert hist.json()["available"] is False
