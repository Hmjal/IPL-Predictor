"""Comprehensive API tests: missing models (503), fixture-model predictions, and validation."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.core.config import settings
from app.main import app
from ml.feature_engineering.schema import FEATURE_SCHEMA


def _build_tiny_fixture_artifacts(artifacts_dir: Path) -> None:
    """Create tiny deterministic fixture models in tmp_path (TESTS ONLY)."""
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    (artifacts_dir / "feature_schema.json").write_text(
        json.dumps(FEATURE_SCHEMA, indent=2), encoding="utf-8"
    )

    def _fit_dummy(num_cols: list[str], cat_cols: list[str]) -> Pipeline:
        rows = []
        for i in range(10):
            row = {c: float(i % 3 + 1) for c in num_cols}
            for c in cat_cols:
                row[c] = "Mumbai Indians" if i % 2 == 0 else "Chennai Super Kings"
            rows.append(row)
        X = pd.DataFrame(rows)
        y = np.array([i % 2 for i in range(10)])
        prep = ColumnTransformer(
            [
                ("num", StandardScaler(), num_cols),
                ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols),
            ]
        )
        pipe = Pipeline([("prep", prep), ("clf", LogisticRegression(max_iter=200))])
        pipe.fit(X, y)
        return pipe

    pre_num = [f["name"] for f in FEATURE_SCHEMA["pre_match"]["numeric_features"]]
    toss_num = [f["name"] for f in FEATURE_SCHEMA["pre_match"]["post_toss_extra_features"]]
    pre_cat = FEATURE_SCHEMA["pre_match"]["categorical_features"]
    live_num = [f["name"] for f in FEATURE_SCHEMA["live_chase"]["numeric_features"]]
    live_cat = FEATURE_SCHEMA["live_chase"]["categorical_features"]

    specs = {
        "pre_match": _fit_dummy(pre_num, pre_cat),
        "post_toss": _fit_dummy(pre_num + toss_num, pre_cat),
        "live_chase": _fit_dummy(live_num, live_cat),
    }

    for name, pipe in specs.items():
        mdir = artifacts_dir / name
        mdir.mkdir(parents=True, exist_ok=True)
        joblib.dump(pipe, mdir / "model.joblib")
        joblib.dump(pipe, mdir / "explain_pipeline.joblib")
        (mdir / "metrics.json").write_text(
            json.dumps({"best_model": "test_fixture_lr", "test_metrics": {"accuracy": 0.65}}),
            encoding="utf-8",
        )
        (mdir / "metadata.json").write_text(
            json.dumps(
                {
                    "model_name": name,
                    "model_version": "0.0.1-test-fixture",
                    "feature_schema_version": FEATURE_SCHEMA["schema_version"],
                }
            ),
            encoding="utf-8",
        )

    adir = artifacts_dir / "analytics"
    adir.mkdir(parents=True, exist_ok=True)
    (adir / "teams.json").write_text(
        json.dumps(
            {"Mumbai Indians": {"team": "Mumbai Indians", "latest_elo": 1540.0, "win_rate": 0.56}}
        ),
        encoding="utf-8",
    )
    (adir / "head_to_head.json").write_text("{}", encoding="utf-8")
    (adir / "venues.json").write_text(
        json.dumps([{"venue": "Wankhede Stadium, Mumbai", "matches": 100, "chase_win_rate": 0.54}]),
        encoding="utf-8",
    )
    (adir / "players.json").write_text("[]", encoding="utf-8")


def test_missing_artifacts_returns_503_model_unavailable(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(settings, "model_artifacts_dir", tmp_path / "nonexistent")
    with TestClient(app) as client:
        for route, payload in [
            (
                "/api/v1/predict/pre-match",
                {
                    "team1": "Mumbai Indians",
                    "team2": "Chennai Super Kings",
                    "venue": "Wankhede Stadium, Mumbai",
                },
            ),
            (
                "/api/v1/predict/post-toss",
                {
                    "team1": "Mumbai Indians",
                    "team2": "Chennai Super Kings",
                    "venue": "Wankhede Stadium, Mumbai",
                    "toss_winner": "Mumbai Indians",
                    "toss_decision": "field",
                },
            ),
            (
                "/api/v1/predict/live",
                {
                    "batting_team": "Mumbai Indians",
                    "bowling_team": "Chennai Super Kings",
                    "venue": "Wankhede Stadium, Mumbai",
                    "target": 180,
                    "current_score": 100,
                    "overs": 10.0,
                    "wickets_lost": 2,
                },
            ),
        ]:
            res = client.post(route, json=payload)
            assert res.status_code == 503
            body = res.json()
            assert body["error"]["code"] == "MODEL_UNAVAILABLE"
            assert "X-Request-ID" in res.headers


def test_valid_predictions_with_fixture_models(tmp_path: Path, monkeypatch) -> None:
    _build_tiny_fixture_artifacts(tmp_path)
    monkeypatch.setattr(settings, "model_artifacts_dir", tmp_path)

    with TestClient(app) as client:
        # 1. Pre-match
        r1 = client.post(
            "/api/v1/predict/pre-match",
            json={
                "team1": "Mumbai Indians",
                "team2": "Chennai Super Kings",
                "venue": "Wankhede Stadium, Mumbai",
            },
        )
        assert r1.status_code == 200
        d1 = r1.json()
        assert abs(d1["team_a_win_probability"] + d1["team_b_win_probability"] - 1.0) < 1e-3
        assert len(d1["explainability"]["family_attributions"]) > 0

        # 2. Post-toss
        r2 = client.post(
            "/api/v1/predict/post-toss",
            json={
                "team1": "Mumbai Indians",
                "team2": "Chennai Super Kings",
                "venue": "Wankhede Stadium, Mumbai",
                "toss_winner": "Mumbai Indians",
                "toss_decision": "field",
            },
        )
        assert r2.status_code == 200

        # 3. Live chase
        r3 = client.post(
            "/api/v1/predict/live",
            json={
                "batting_team": "Mumbai Indians",
                "bowling_team": "Chennai Super Kings",
                "venue": "Wankhede Stadium, Mumbai",
                "target": 185,
                "current_score": 110,
                "overs": 12.3,
                "wickets_lost": 3,
            },
        )
        assert r3.status_code == 200
        assert r3.json()["computed_state"]["runs_left"] == 75

        # 4. Models & analytics
        assert client.get("/api/v1/models").status_code == 200
        assert client.get("/api/v1/models/performance").status_code == 200
        assert len(client.get("/api/v1/teams").json()["teams"]) == 15
        assert client.get("/api/v1/venues").status_code == 200


def test_invalid_inputs_return_422(tmp_path: Path, monkeypatch) -> None:
    _build_tiny_fixture_artifacts(tmp_path)
    monkeypatch.setattr(settings, "model_artifacts_dir", tmp_path)

    with TestClient(app) as client:
        # Same teams
        r = client.post(
            "/api/v1/predict/pre-match",
            json={
                "team1": "Mumbai Indians",
                "team2": "Mumbai Indians",
                "venue": "Wankhede Stadium, Mumbai",
            },
        )
        assert r.status_code == 422
        assert r.json()["error"]["code"] == "VALIDATION_ERROR"

        # Invalid overs (.6 balls)
        r = client.post(
            "/api/v1/predict/live",
            json={
                "batting_team": "Mumbai Indians",
                "bowling_team": "Chennai Super Kings",
                "venue": "Wankhede Stadium, Mumbai",
                "target": 180,
                "current_score": 100,
                "overs": 10.6,
                "wickets_lost": 2,
            },
        )
        assert r.status_code == 422

        # Score >= target
        r = client.post(
            "/api/v1/predict/live",
            json={
                "batting_team": "Mumbai Indians",
                "bowling_team": "Chennai Super Kings",
                "venue": "Wankhede Stadium, Mumbai",
                "target": 180,
                "current_score": 180,
                "overs": 19.0,
                "wickets_lost": 2,
            },
        )
        assert r.status_code == 422

        # Wickets > 10
        r = client.post(
            "/api/v1/predict/live",
            json={
                "batting_team": "Mumbai Indians",
                "bowling_team": "Chennai Super Kings",
                "venue": "Wankhede Stadium, Mumbai",
                "target": 180,
                "current_score": 100,
                "overs": 15.0,
                "wickets_lost": 11,
            },
        )
        assert r.status_code == 422

        # Swagger /docs
        assert client.get("/docs").status_code == 200
