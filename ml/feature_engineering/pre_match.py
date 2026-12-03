"""Point-in-time pre-match and post-toss feature engineering (strictly no leakage)."""

from __future__ import annotations

from collections import defaultdict, deque
from typing import Any

import numpy as np
import pandas as pd

from ml.feature_engineering.elo import EloConfig, compute_point_in_time_elo

HOME_CITIES: dict[str, set[str]] = {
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


def assign_chronological_split(
    df: pd.DataFrame,
    train_end_season: int = 2022,
    val_end_season: int = 2024,
) -> pd.Series:
    """Assign 'train', 'val', or 'test' strictly by season."""
    seasons = df["season"].astype(int)
    return pd.Series(
        np.where(
            seasons <= train_end_season,
            "train",
            np.where(seasons <= val_end_season, "val", "test"),
        ),
        index=df.index,
    )


def _compute_match_team_runs(deliveries_df: pd.DataFrame) -> dict[tuple[str, str], int]:
    """Return {(match_id, batting_team): total_runs} from deliveries."""
    if deliveries_df.empty:
        return {}
    grouped = (
        deliveries_df.groupby(["match_id", "batting_team"], as_index=False)["runs_total"]
        .sum()
        .itertuples(index=False)
    )
    return {(str(r.match_id), str(r.batting_team)): int(r.runs_total) for r in grouped}


def _compute_player_match_stats(
    deliveries_df: pd.DataFrame,
) -> dict[str, list[tuple[str, int, int]]]:
    """
    Return {match_id: [(player_name, runs_scored, wickets_taken), ...]}
    for point-in-time Playing XI aggregation.
    """
    if deliveries_df.empty:
        return {}
    bat = deliveries_df.groupby(["match_id", "batter"], as_index=False)["runs_batter"].sum()
    bowl = deliveries_df[deliveries_df["is_wicket"] & ~deliveries_df["wicket_kind"].eq("run out")]
    bowl_agg = bowl.groupby(["match_id", "bowler"], as_index=False)["is_wicket"].sum()

    bat_map: dict[tuple[str, str], int] = {
        (str(r.match_id), str(r.batter)): int(r.runs_batter) for r in bat.itertuples(index=False)
    }
    bowl_map: dict[tuple[str, str], int] = {
        (str(r.match_id), str(r.bowler)): int(r.is_wicket) for r in bowl_agg.itertuples(index=False)
    }
    keys = set(bat_map.keys()) | set(bowl_map.keys())
    per_match: dict[str, list[tuple[str, int, int]]] = defaultdict(list)
    for mid, player in keys:
        per_match[mid].append(
            (player, bat_map.get((mid, player), 0), bowl_map.get((mid, player), 0))
        )
    return per_match


def _mean_or_default(values: deque[float] | list[float], default: float) -> float:
    return float(sum(values) / len(values)) if values else default


def build_pre_match_features(
    matches_df: pd.DataFrame,
    deliveries_df: pd.DataFrame | None = None,
    elo_config: EloConfig | None = None,
) -> pd.DataFrame:
    """
    Build point-in-time pre-match and post-toss features for every match.

    POINT-IN-TIME RULE:
    Every feature for match M uses ONLY matches with `match_date < M.match_date`.
    Deleting all matches after M's date produces identical feature values for M.
    """
    if matches_df.empty:
        return pd.DataFrame()

    df = matches_df.sort_values(["match_date", "match_id"]).reset_index(drop=True)
    elo_df = compute_point_in_time_elo(df, config=elo_config)
    elo_lookup = elo_df.set_index("match_id").to_dict(orient="index")

    d_df = deliveries_df if deliveries_df is not None else pd.DataFrame()
    team_runs_lookup = _compute_match_team_runs(d_df)
    player_stats_lookup = _compute_player_match_stats(d_df)

    # Point-in-time state dictionaries (updated ONLY after each match_date finishes)
    team_results_5: dict[str, deque[float]] = defaultdict(lambda: deque(maxlen=5))
    team_results_10: dict[str, deque[float]] = defaultdict(lambda: deque(maxlen=10))
    team_runs_for_5: dict[str, deque[float]] = defaultdict(lambda: deque(maxlen=5))
    team_runs_against_5: dict[str, deque[float]] = defaultdict(lambda: deque(maxlen=5))
    h2h_wins: dict[tuple[str, str], list[float]] = defaultdict(list)
    venue_chase_wins: dict[str, list[float]] = defaultdict(list)
    team_venue_wins: dict[tuple[str, str], list[float]] = defaultdict(list)
    player_runs_hist: dict[str, deque[float]] = defaultdict(lambda: deque(maxlen=10))
    player_wickets_hist: dict[str, deque[float]] = defaultdict(lambda: deque(maxlen=10))

    feature_rows: list[dict[str, Any]] = []

    for match_date, day_group in df.groupby("match_date", sort=True):
        day_updates: list[Any] = []

        for row in day_group.itertuples(index=False):
            mid = str(row.match_id)
            t1 = str(row.team1)
            t2 = str(row.team2)
            venue = str(row.venue)
            city = str(row.city) if pd.notna(row.city) else ""

            elo_info = elo_lookup[mid]
            p1_list = [p for p in str(getattr(row, "players_team1", "")).split("|") if p]
            p2_list = [p for p in str(getattr(row, "players_team2", "")).split("|") if p]

            xi_t1_runs = _mean_or_default(
                [_mean_or_default(player_runs_hist[p], 15.0) for p in p1_list], 15.0
            )
            xi_t2_runs = _mean_or_default(
                [_mean_or_default(player_runs_hist[p], 15.0) for p in p2_list], 15.0
            )
            xi_t1_wkts = _mean_or_default(
                [_mean_or_default(player_wickets_hist[p], 0.5) for p in p1_list], 0.5
            )
            xi_t2_wkts = _mean_or_default(
                [_mean_or_default(player_wickets_hist[p], 0.5) for p in p2_list], 0.5
            )

            winner = getattr(row, "winner", None)
            target_val = int(winner == t1) if pd.notna(winner) else np.nan

            feature_rows.append(
                {
                    "match_id": mid,
                    "season": int(row.season),
                    "match_date": str(match_date),
                    "team1": t1,
                    "team2": t2,
                    "venue": venue,
                    "elo_team1": float(elo_info["elo_team1"]),
                    "elo_team2": float(elo_info["elo_team2"]),
                    "elo_diff": float(elo_info["elo_diff"]),
                    "team1_recent_win_rate_5": _mean_or_default(team_results_5[t1], 0.5),
                    "team2_recent_win_rate_5": _mean_or_default(team_results_5[t2], 0.5),
                    "team1_recent_win_rate_10": _mean_or_default(team_results_10[t1], 0.5),
                    "team2_recent_win_rate_10": _mean_or_default(team_results_10[t2], 0.5),
                    "h2h_team1_win_rate": _mean_or_default(h2h_wins[(t1, t2)], 0.5),
                    "venue_chase_win_rate": _mean_or_default(venue_chase_wins[venue], 0.5),
                    "team1_venue_win_rate": _mean_or_default(team_venue_wins[(t1, venue)], 0.5),
                    "team2_venue_win_rate": _mean_or_default(team_venue_wins[(t2, venue)], 0.5),
                    "team1_home_advantage": int(city in HOME_CITIES.get(t1, set())),
                    "team2_home_advantage": int(city in HOME_CITIES.get(t2, set())),
                    "team1_avg_runs_for_5": _mean_or_default(team_runs_for_5[t1], 160.0),
                    "team2_avg_runs_for_5": _mean_or_default(team_runs_for_5[t2], 160.0),
                    "team1_avg_runs_against_5": _mean_or_default(team_runs_against_5[t1], 160.0),
                    "team2_avg_runs_against_5": _mean_or_default(team_runs_against_5[t2], 160.0),
                    "xi_team1_avg_runs": xi_t1_runs,
                    "xi_team2_avg_runs": xi_t2_runs,
                    "xi_team1_avg_wickets": xi_t1_wkts,
                    "xi_team2_avg_wickets": xi_t2_wkts,
                    "is_impact_player_era": int(int(row.season) >= 2023),
                    # Post-toss features
                    "toss_winner_is_team1": int(getattr(row, "toss_winner", None) == t1),
                    "toss_decision_field": int(getattr(row, "toss_decision", None) == "field"),
                    # Target
                    "team1_won": target_val,
                }
            )
            day_updates.append(row)

        # Update historical state ONLY after all matches on match_date are processed
        for row in day_updates:
            mid = str(row.match_id)
            t1 = str(row.team1)
            t2 = str(row.team2)
            venue = str(row.venue)
            winner = getattr(row, "winner", None)

            if pd.notna(winner) and winner in (t1, t2):
                t1_win = 1.0 if winner == t1 else 0.0
                t2_win = 1.0 - t1_win

                team_results_5[t1].append(t1_win)
                team_results_5[t2].append(t2_win)
                team_results_10[t1].append(t1_win)
                team_results_10[t2].append(t2_win)

                h2h_wins[(t1, t2)].append(t1_win)
                h2h_wins[(t2, t1)].append(t2_win)

                team_venue_wins[(t1, venue)].append(t1_win)
                team_venue_wins[(t2, venue)].append(t2_win)

                # Chasing team won if win_by_wickets is populated
                if pd.notna(getattr(row, "win_by_wickets", np.nan)):
                    venue_chase_wins[venue].append(1.0)
                elif pd.notna(getattr(row, "win_by_runs", np.nan)):
                    venue_chase_wins[venue].append(0.0)

            r1 = team_runs_lookup.get((mid, t1))
            r2 = team_runs_lookup.get((mid, t2))
            if r1 is not None and r2 is not None:
                team_runs_for_5[t1].append(float(r1))
                team_runs_against_5[t1].append(float(r2))
                team_runs_for_5[t2].append(float(r2))
                team_runs_against_5[t2].append(float(r1))

            for player, p_runs, p_wkts in player_stats_lookup.get(mid, []):
                player_runs_hist[player].append(float(p_runs))
                player_wickets_hist[player].append(float(p_wkts))

    out = pd.DataFrame(feature_rows)
    out["split"] = assign_chronological_split(out)
    return out
