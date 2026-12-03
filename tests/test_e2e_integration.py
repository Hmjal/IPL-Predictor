"""Cross-service end-to-end integration test (preprocessing -> features -> API -> history)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import mongomock
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# Allow importing both ml.* and backend.app.*
REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402
from app.db import mongo  # noqa: E402
from app.db.mongo import MongoManager  # noqa: E402
from app.main import app  # noqa: E402
from ml.feature_engineering.live_chase import build_live_chase_features  # noqa: E402
from ml.feature_engineering.pre_match import build_pre_match_features  # noqa: E402
from ml.feature_engineering.schema import FEATURE_SCHEMA  # noqa: E402
from ml.preprocessing.cleaner import clean_dataset  # noqa: E402


def test_end_to_end_pipeline_with_fixture_model(tmp_path: Path, monkeypatch) -> None:
    """Verify cleaning -> point-in-time features -> fixture model -> API -> history round-trip."""
    raw_matches = pd.DataFrame(
        [
            {
                "match_id": "e2e_1",
                "season": 2023,
                "match_date": "2023-04-01",
                "team1": "Delhi Daredevils",
                "team2": "Mumbai Indians",
                "venue": "Wankhede Stadium",
                "city": "Mumbai",
                "toss_winner": "Mumbai Indians",
                "toss_decision": "field",
                "winner": "Mumbai Indians",
                "eliminator": None,
                "result": "normal",
                "method": None,
                "win_by_runs": None,
                "win_by_wickets": 6,
                "players_team1": "P1|P2",
                "players_team2": "P3|P4",
                "data_source": "cricsheet",
            },
            {
                "match_id": "e2e_2",
                "season": 2024,
                "match_date": "2024-04-05",
                "team1": "Mumbai Indians",
                "team2": "Chennai Super Kings",
                "venue": "Wankhede Stadium",
                "city": "Mumbai",
                "toss_winner": "Chennai Super Kings",
                "toss_decision": "bat",
                "winner": "Chennai Super Kings",
                "eliminator": None,
                "result": "normal",
                "method": None,
                "win_by_runs": 15,
                "win_by_wickets": None,
                "players_team1": "P3|P4",
                "players_team2": "P5|P6",
                "data_source": "cricsheet",
            },
        ]
    )
    raw_deliveries = pd.DataFrame(
        [
            {
                "match_id": "e2e_1",
                "inning": 1,
                "is_super_over": False,
                "over": 0,
                "ball": 1,
                "batting_team": "Delhi Daredevils",
                "bowling_team": "Mumbai Indians",
                "batter": "P1",
                "bowler": "P3",
                "non_striker": "P2",
                "runs_batter": 170,
                "runs_extras": 0,
                "runs_total": 170,
                "extras_type": "",
                "is_wide": False,
                "is_noball": False,
                "is_wicket": False,
                "player_dismissed": None,
                "wicket_kind": None,
            },
            {
                "match_id": "e2e_1",
                "inning": 2,
                "is_super_over": False,
                "over": 0,
                "ball": 1,
                "batting_team": "Mumbai Indians",
                "bowling_team": "Delhi Daredevils",
                "batter": "P3",
                "bowler": "P1",
                "non_striker": "P4",
                "runs_batter": 4,
                "runs_extras": 0,
                "runs_total": 4,
                "extras_type": "",
                "is_wide": False,
                "is_noball": False,
                "is_wicket": False,
                "player_dismissed": None,
                "wicket_kind": None,
            },
        ]
    )

    m_clean, d_clean, _ = clean_dataset(raw_matches, raw_deliveries)
    pre_feats = build_pre_match_features(m_clean, d_clean)
    live_feats = build_live_chase_features(m_clean, d_clean)
    assert len(pre_feats) == 2
    assert len(live_feats) == 1

    # Train a tiny fixture model on the schema columns
    pre_num = [f["name"] for f in FEATURE_SCHEMA["pre_match"]["numeric_features"]]
    pre_cat = FEATURE_SCHEMA["pre_match"]["categorical_features"]
    X = pre_feats[pre_num + pre_cat]
    y = np.array([0, 1])

    prep = ColumnTransformer(
        [
            ("num", StandardScaler(), pre_num),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), pre_cat),
        ]
    )
    pipe = Pipeline([("prep", prep), ("clf", LogisticRegression(max_iter=200))])
    pipe.fit(X, y)

    (tmp_path / "feature_schema.json").write_text(json.dumps(FEATURE_SCHEMA), encoding="utf-8")
    mdir = tmp_path / "pre_match"
    mdir.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipe, mdir / "model.joblib")
    joblib.dump(pipe, mdir / "explain_pipeline.joblib")
    (mdir / "metrics.json").write_text(json.dumps({"best_model": "e2e_fixture"}), encoding="utf-8")
    (mdir / "metadata.json").write_text(
        json.dumps(
            {
                "model_name": "pre_match",
                "model_version": "0.0.1-e2e",
                "feature_schema_version": FEATURE_SCHEMA["schema_version"],
            }
        ),
        encoding="utf-8",
    )

    monkeypatch.setattr(settings, "model_artifacts_dir", tmp_path)
    mock_client = mongomock.MongoClient()

    class _MockMgr(MongoManager):
        def connect(self) -> None:
            self.client = mock_client

    with TestClient(app) as client:
        mgr = _MockMgr("mongodb://mock", "e2e")
        mgr.connect()
        monkeypatch.setattr(mongo, "mongo_manager", mgr)

        res = client.post(
            "/api/v1/predict/pre-match",
            json={
                "team1": "Mumbai Indians",
                "team2": "Chennai Super Kings",
                "venue": "Wankhede Stadium, Mumbai",
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["history_saved"] is True
        assert abs(body["team_a_win_probability"] + body["team_b_win_probability"] - 1.0) < 1e-3
