"""Ball-by-ball second-innings chase feature engineering (strictly no DLS/Super Over)."""

from __future__ import annotations

from collections import deque
from typing import Any

import numpy as np
import pandas as pd

from ml.feature_engineering.pre_match import assign_chronological_split

MAX_CHASE_BALLS = 120
MAX_WICKETS = 10


def compute_chase_state_metrics(
    target: int,
    current_score: int,
    balls_bowled: int,
    wickets_lost: int,
) -> dict[str, float]:
    """Compute core live chase state metrics from exact scoreboard inputs."""
    runs_left = max(0, target - current_score)
    balls_left = max(0, MAX_CHASE_BALLS - balls_bowled)
    wickets_left = max(0, MAX_WICKETS - wickets_lost)

    crr = (current_score * 6.0 / balls_bowled) if balls_bowled > 0 else 0.0
    if balls_left > 0:
        rrr = runs_left * 6.0 / balls_left
    else:
        rrr = 0.0 if runs_left == 0 else 36.0

    rrr_minus_crr = rrr - crr
    balls_per_required_boundary = (balls_left / max(1.0, runs_left / 4.0)) if runs_left > 0 else 0.0

    return {
        "runs_left": float(runs_left),
        "balls_left": float(balls_left),
        "wickets_left": float(wickets_left),
        "current_run_rate": float(crr),
        "required_run_rate": float(rrr),
        "rrr_minus_crr": float(rrr_minus_crr),
        "balls_per_required_boundary": float(balls_per_required_boundary),
    }


def build_live_chase_features(
    matches_df: pd.DataFrame,
    deliveries_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Build second-innings ball-by-ball features for non-DLS matches.

    Excludes DLS matches because the chase target is revised mid-match.
    Assigns match-level chronological splits so all deliveries of a match stay together.
    """
    if matches_df.empty or deliveries_df.empty:
        return pd.DataFrame()

    # Exclude DLS matches from live chase model
    eligible_matches = matches_df[~matches_df["is_dls"]].copy()
    eligible_matches["split"] = assign_chronological_split(eligible_matches)
    match_meta = eligible_matches.set_index("match_id").to_dict(orient="index")

    # Compute 1st-innings totals -> target = innings_1_total + 1
    inn1 = (
        deliveries_df[deliveries_df["inning"] == 1]
        .groupby("match_id")["runs_total"]
        .sum()
        .to_dict()
    )

    inn2 = deliveries_df[
        (deliveries_df["inning"] == 2) & (deliveries_df["match_id"].isin(match_meta.keys()))
    ].sort_values(["match_id", "over", "ball"])

    rows: list[dict[str, Any]] = []

    for match_id, m_deliv in inn2.groupby("match_id", sort=False):
        mid = str(match_id)
        if mid not in inn1:
            continue
        meta = match_meta[mid]
        target = int(inn1[mid]) + 1

        current_score = 0
        balls_bowled = 0
        wickets_lost = 0
        last_12_runs: deque[int] = deque(maxlen=12)
        last_30_runs: deque[int] = deque(maxlen=30)
        last_30_wkts: deque[int] = deque(maxlen=30)

        for d in m_deliv.itertuples(index=False):
            runs_total = int(d.runs_total)
            is_legal = not bool(d.is_wide) and not bool(d.is_noball)
            is_wkt = int(bool(d.is_wicket))

            current_score += runs_total
            if is_legal:
                balls_bowled += 1
            wickets_lost += is_wkt

            last_12_runs.append(runs_total)
            last_30_runs.append(runs_total)
            last_30_wkts.append(is_wkt)

            metrics = compute_chase_state_metrics(
                target=target,
                current_score=current_score,
                balls_bowled=balls_bowled,
                wickets_lost=wickets_lost,
            )

            winner = meta.get("winner")
            batting_team = str(d.batting_team)
            chasing_won = int(winner == batting_team) if pd.notna(winner) else np.nan

            rows.append(
                {
                    "match_id": mid,
                    "season": int(meta["season"]),
                    "split": str(meta["split"]),
                    "batting_team": batting_team,
                    "bowling_team": str(d.bowling_team),
                    "venue": str(meta["venue"]),
                    "target": int(target),
                    "current_score": int(current_score),
                    "runs_left": int(metrics["runs_left"]),
                    "balls_left": int(metrics["balls_left"]),
                    "wickets_left": int(metrics["wickets_left"]),
                    "current_run_rate": metrics["current_run_rate"],
                    "required_run_rate": metrics["required_run_rate"],
                    "runs_last_12_balls": int(sum(last_12_runs)),
                    "runs_last_30_balls": int(sum(last_30_runs)),
                    "wickets_last_30_balls": int(sum(last_30_wkts)),
                    "rrr_minus_crr": metrics["rrr_minus_crr"],
                    "balls_per_required_boundary": metrics["balls_per_required_boundary"],
                    "is_impact_player_era": int(bool(meta["is_impact_player_era"])),
                    "chasing_team_won": chasing_won,
                }
            )

    return pd.DataFrame(rows)
