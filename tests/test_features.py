"""Point-in-time leakage tests and hand-calculated unit tests for Phase 4."""

from __future__ import annotations

import pandas as pd
import pytest

from ml.feature_engineering.elo import INITIAL_ELO, compute_point_in_time_elo
from ml.feature_engineering.live_chase import (
    build_live_chase_features,
    compute_chase_state_metrics,
)
from ml.feature_engineering.pre_match import build_pre_match_features


def _sample_matches_for_leakage() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "match_id": "m1",
                "season": 2021,
                "match_date": "2021-04-10",
                "team1": "Mumbai Indians",
                "team2": "Chennai Super Kings",
                "venue": "Wankhede Stadium, Mumbai",
                "city": "Mumbai",
                "toss_winner": "Mumbai Indians",
                "toss_decision": "bat",
                "winner": "Mumbai Indians",
                "win_by_runs": 12,
                "win_by_wickets": None,
                "players_team1": "P1|P2",
                "players_team2": "P3|P4",
                "is_dls": False,
                "is_impact_player_era": False,
            },
            {
                "match_id": "m2",
                "season": 2022,
                "match_date": "2022-04-15",
                "team1": "Chennai Super Kings",
                "team2": "Mumbai Indians",
                "venue": "MA Chidambaram Stadium, Chepauk, Chennai",
                "city": "Chennai",
                "toss_winner": "Chennai Super Kings",
                "toss_decision": "field",
                "winner": "Chennai Super Kings",
                "win_by_runs": None,
                "win_by_wickets": 5,
                "players_team1": "P3|P4",
                "players_team2": "P1|P2",
                "is_dls": False,
                "is_impact_player_era": False,
            },
            {
                "match_id": "m3",
                "season": 2023,
                "match_date": "2023-04-20",
                "team1": "Mumbai Indians",
                "team2": "Chennai Super Kings",
                "venue": "Wankhede Stadium, Mumbai",
                "city": "Mumbai",
                "toss_winner": "Chennai Super Kings",
                "toss_decision": "field",
                "winner": "Mumbai Indians",
                "win_by_runs": 20,
                "win_by_wickets": None,
                "players_team1": "P1|P2",
                "players_team2": "P3|P4",
                "is_dls": False,
                "is_impact_player_era": True,
            },
            {
                "match_id": "m4",
                "season": 2025,
                "match_date": "2025-04-25",
                "team1": "Chennai Super Kings",
                "team2": "Mumbai Indians",
                "venue": "MA Chidambaram Stadium, Chepauk, Chennai",
                "city": "Chennai",
                "toss_winner": "Mumbai Indians",
                "toss_decision": "bat",
                "winner": "Chennai Super Kings",
                "win_by_runs": None,
                "win_by_wickets": 3,
                "players_team1": "P3|P4",
                "players_team2": "P1|P2",
                "is_dls": False,
                "is_impact_player_era": True,
            },
        ]
    )


def _sample_deliveries_for_leakage() -> pd.DataFrame:
    rows = []
    for mid, t1, t2 in [
        ("m1", "Mumbai Indians", "Chennai Super Kings"),
        ("m2", "Chennai Super Kings", "Mumbai Indians"),
        ("m3", "Mumbai Indians", "Chennai Super Kings"),
        ("m4", "Chennai Super Kings", "Mumbai Indians"),
    ]:
        # 1st innings: 180 runs
        rows.append(
            {
                "match_id": mid,
                "inning": 1,
                "over": 0,
                "ball": 1,
                "batting_team": t1,
                "bowling_team": t2,
                "batter": "P1",
                "bowler": "P3",
                "runs_batter": 180,
                "runs_total": 180,
                "is_wide": False,
                "is_noball": False,
                "is_wicket": False,
                "wicket_kind": None,
            }
        )
        # 2nd innings: 2 deliveries
        rows.append(
            {
                "match_id": mid,
                "inning": 2,
                "over": 0,
                "ball": 1,
                "batting_team": t2,
                "bowling_team": t1,
                "batter": "P3",
                "bowler": "P1",
                "runs_batter": 4,
                "runs_total": 4,
                "is_wide": False,
                "is_noball": False,
                "is_wicket": False,
                "wicket_kind": None,
            }
        )
        rows.append(
            {
                "match_id": mid,
                "inning": 2,
                "over": 0,
                "ball": 2,
                "batting_team": t2,
                "bowling_team": t1,
                "batter": "P3",
                "bowler": "P1",
                "runs_batter": 0,
                "runs_total": 0,
                "is_wide": False,
                "is_noball": False,
                "is_wicket": True,
                "wicket_kind": "bowled",
            }
        )
    return pd.DataFrame(rows)


def test_pre_match_no_future_leakage() -> None:
    """Deleting all matches after M's date must yield identical features for M."""
    matches = _sample_matches_for_leakage()
    deliveries = _sample_deliveries_for_leakage()

    full_feats = build_pre_match_features(matches, deliveries)
    m2_full = full_feats.loc[full_feats["match_id"] == "m2"].iloc[0]

    # Delete all matches after m2's date
    truncated_matches = matches[matches["match_date"] <= "2022-04-15"].copy()
    truncated_deliveries = deliveries[deliveries["match_id"].isin({"m1", "m2"})].copy()
    trunc_feats = build_pre_match_features(truncated_matches, truncated_deliveries)
    m2_trunc = trunc_feats.loc[trunc_feats["match_id"] == "m2"].iloc[0]

    pd.testing.assert_series_equal(m2_full, m2_trunc)


def test_pre_match_features_do_not_use_match_result() -> None:
    """Flipping M's winner must not change any pre-match or post-toss feature for M."""
    matches = _sample_matches_for_leakage()
    deliveries = _sample_deliveries_for_leakage()

    feats_orig = build_pre_match_features(matches, deliveries)

    flipped = matches.copy()
    flipped.loc[flipped["match_id"] == "m3", "winner"] = "Chennai Super Kings"
    feats_flipped = build_pre_match_features(flipped, deliveries)

    feature_cols = [c for c in feats_orig.columns if c != "team1_won"]
    row_orig = feats_orig.loc[feats_orig["match_id"] == "m3", feature_cols].iloc[0]
    row_flip = feats_flipped.loc[feats_flipped["match_id"] == "m3", feature_cols].iloc[0]
    pd.testing.assert_series_equal(row_orig, row_flip)


def test_no_match_in_multiple_splits() -> None:
    """No match_id may appear in more than one split for pre-match or live chase."""
    matches = _sample_matches_for_leakage()
    deliveries = _sample_deliveries_for_leakage()

    pre = build_pre_match_features(matches, deliveries)
    live = build_live_chase_features(matches, deliveries)

    for df in (pre, live):
        train_ids = set(df.loc[df["split"] == "train", "match_id"])
        val_ids = set(df.loc[df["split"] == "val", "match_id"])
        test_ids = set(df.loc[df["split"] == "test", "match_id"])
        assert train_ids.isdisjoint(val_ids)
        assert train_ids.isdisjoint(test_ids)
        assert val_ids.isdisjoint(test_ids)


def test_elo_season_decay() -> None:
    """Elo ratings must mean-revert toward 1500 across a season boundary."""
    matches = _sample_matches_for_leakage().iloc[:2].copy()
    elo_df = compute_point_in_time_elo(matches)
    m1 = elo_df.loc[elo_df["match_id"] == "m1"].iloc[0]
    m2 = elo_df.loc[elo_df["match_id"] == "m2"].iloc[0]

    assert m1["elo_team1"] == INITIAL_ELO
    # After m1 (2021), Mumbai gained 12.0 points -> 1512.0; into 2022 decay 0.75 -> 1509.0
    assert m2["elo_team2"] == pytest.approx(1509.0)
    assert m2["elo_team1"] == pytest.approx(1491.0)


def test_hand_calculated_live_chase_metrics() -> None:
    """Verify CRR, RRR, balls left, wickets left, and pressure indicators by hand."""
    # Target 181, current score 90, 60 legal balls (10.0 overs), 2 wickets lost
    m = compute_chase_state_metrics(
        target=181,
        current_score=90,
        balls_bowled=60,
        wickets_lost=2,
    )
    assert m["runs_left"] == 91.0
    assert m["balls_left"] == 60.0
    assert m["wickets_left"] == 8.0
    assert m["current_run_rate"] == pytest.approx(9.0)
    assert m["required_run_rate"] == pytest.approx(9.1)
    assert m["rrr_minus_crr"] == pytest.approx(0.1)
    assert m["balls_per_required_boundary"] == pytest.approx(60.0 / (91.0 / 4.0))
