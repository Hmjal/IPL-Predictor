"""Inference-time feature builder matching ml/feature_engineering/feature_schema.json."""

from __future__ import annotations

from typing import Any

import pandas as pd

from app.ml.model_loader import ModelRegistry
from app.schemas.predict import LiveChaseRequest, PostTossRequest, PreMatchRequest, overs_to_balls

HOME_VENUE_CITIES: dict[str, set[str]] = {
    "Chennai Super Kings": {"Chennai"},
    "Deccan Chargers": {"Hyderabad", "Visakhapatnam"},
    "Delhi Capitals": {"Delhi"},
    "Gujarat Lions": {"Rajkot"},
    "Gujarat Titans": {"Ahmedabad"},
    "Kochi Tuskers Kerala": {"Kochi"},
    "Kolkata Knight Riders": {"Kolkata"},
    "Lucknow Super Giants": {"Lucknow"},
    "Mumbai Indians": {"Mumbai"},
    "Pune Warriors India": {"Pune"},
    "Punjab Kings": {"Chandigarh", "New Chandigarh", "Dharamsala"},
    "Rajasthan Royals": {"Jaipur"},
    "Rising Pune Supergiant": {"Pune"},
    "Royal Challengers Bengaluru": {"Bengaluru"},
    "Sunrisers Hyderabad": {"Hyderabad"},
}


def _team_elo(registry: ModelRegistry, team: str) -> float:
    return float(registry.analytics_teams.get(team, {}).get("latest_elo", 1500.0))


def _team_recent_win_rate(registry: ModelRegistry, team: str) -> float:
    return float(registry.analytics_teams.get(team, {}).get("win_rate", 0.5))


def _h2h_win_rate(registry: ModelRegistry, team1: str, team2: str) -> float:
    t_a, t_b = sorted([team1, team2])
    rec = registry.analytics_h2h.get(f"{t_a}__VS__{t_b}")
    if not rec or rec.get("matches", 0) == 0:
        return 0.5
    t1_wins = rec["team_a_wins"] if team1 == t_a else rec["team_b_wins"]
    return float(t1_wins / rec["matches"])


def _venue_chase_rate(registry: ModelRegistry, venue: str) -> float:
    for v in registry.analytics_venues:
        if v.get("venue") == venue:
            return float(v.get("chase_win_rate", 0.5))
    return 0.5


def _is_home_venue(team: str, venue: str) -> int:
    cities = HOME_VENUE_CITIES.get(team, set())
    return int(any(city.lower() in venue.lower() for city in cities))


def build_pre_match_dataframe(
    req: PreMatchRequest | PostTossRequest,
    registry: ModelRegistry,
    include_toss: bool = False,
) -> pd.DataFrame:
    """Build single-row DataFrame for pre_match or post_toss inference."""
    elo1 = _team_elo(registry, req.team1)
    elo2 = _team_elo(registry, req.team2)
    wr1 = _team_recent_win_rate(registry, req.team1)
    wr2 = _team_recent_win_rate(registry, req.team2)
    h2h = _h2h_win_rate(registry, req.team1, req.team2)
    v_chase = _venue_chase_rate(registry, req.venue)

    row: dict[str, Any] = {
        "elo_team1": elo1,
        "elo_team2": elo2,
        "elo_diff": elo1 - elo2,
        "team1_recent_win_rate_5": wr1,
        "team2_recent_win_rate_5": wr2,
        "team1_recent_win_rate_10": wr1,
        "team2_recent_win_rate_10": wr2,
        "h2h_team1_win_rate": h2h,
        "venue_chase_win_rate": v_chase,
        "team1_venue_win_rate": wr1,
        "team2_venue_win_rate": wr2,
        "team1_home_advantage": _is_home_venue(req.team1, req.venue),
        "team2_home_advantage": _is_home_venue(req.team2, req.venue),
        "team1_avg_runs_for_5": 165.0,
        "team2_avg_runs_for_5": 165.0,
        "team1_avg_runs_against_5": 165.0,
        "team2_avg_runs_against_5": 165.0,
        "xi_team1_avg_runs": 18.0,
        "xi_team2_avg_runs": 18.0,
        "xi_team1_avg_wickets": 0.6,
        "xi_team2_avg_wickets": 0.6,
        "is_impact_player_era": int(req.is_impact_player_era),
        "team1": req.team1,
        "team2": req.team2,
        "venue": req.venue,
    }
    if include_toss and isinstance(req, PostTossRequest):
        row["toss_winner_is_team1"] = int(req.toss_winner == req.team1)
        row["toss_decision_field"] = int(req.toss_decision == "field")

    return pd.DataFrame([row])


def build_live_chase_dataframe(
    req: LiveChaseRequest,
) -> tuple[pd.DataFrame, dict[str, float | int]]:
    """Build single-row DataFrame and computed scoreboard metrics for live chase inference."""
    balls_bowled = overs_to_balls(req.overs)
    runs_left = max(0, req.target - req.current_score)
    balls_left = max(0, 120 - balls_bowled)
    wickets_left = max(0, 10 - req.wickets_lost)

    crr = (req.current_score * 6.0 / balls_bowled) if balls_bowled > 0 else 0.0
    if balls_left > 0:
        rrr = runs_left * 6.0 / balls_left
    else:
        rrr = 0.0 if runs_left == 0 else 36.0

    rrr_minus_crr = rrr - crr
    balls_per_req_boundary = (balls_left / max(1.0, runs_left / 4.0)) if runs_left > 0 else 0.0

    row: dict[str, Any] = {
        "target": int(req.target),
        "runs_left": int(runs_left),
        "balls_left": int(balls_left),
        "wickets_left": int(wickets_left),
        "current_run_rate": float(crr),
        "required_run_rate": float(rrr),
        "runs_last_12_balls": int(req.runs_last_12_balls),
        "runs_last_30_balls": int(req.runs_last_30_balls),
        "wickets_last_30_balls": int(req.wickets_last_30_balls),
        "rrr_minus_crr": float(rrr_minus_crr),
        "balls_per_required_boundary": float(balls_per_req_boundary),
        "is_impact_player_era": int(req.is_impact_player_era),
        "batting_team": req.batting_team,
        "bowling_team": req.bowling_team,
        "venue": req.venue,
    }
    computed = {
        "runs_left": int(runs_left),
        "balls_left": int(balls_left),
        "wickets_left": int(wickets_left),
        "current_run_rate": round(crr, 2),
        "required_run_rate": round(rrr, 2),
        "rrr_minus_crr": round(rrr_minus_crr, 2),
    }
    return pd.DataFrame([row]), computed
