"""Precompute static Team, Player, Head-to-Head, Venue, and Historical analytics tables."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import pandas as pd

from ml.feature_engineering.elo import compute_point_in_time_elo


def compute_analytics_tables(
    matches_df: pd.DataFrame,
    deliveries_df: pd.DataFrame,
) -> dict[str, Any]:
    """Build static JSON/Parquet-ready analytics tables from clean IPL data."""
    elo_df = compute_point_in_time_elo(matches_df)
    m_df = matches_df.merge(elo_df, on="match_id", how="left")

    # 1. Team analytics
    team_stats: dict[str, dict[str, Any]] = {}
    all_teams = sorted(set(m_df["team1"]).union(set(m_df["team2"])))
    for team in all_teams:
        t_matches = m_df[(m_df["team1"] == team) | (m_df["team2"] == team)]
        wins = int((t_matches["winner"] == team).sum())
        total = int(len(t_matches))
        latest_row = t_matches.sort_values(["match_date", "match_id"]).iloc[-1]
        latest_elo = (
            float(latest_row["elo_team1"])
            if latest_row["team1"] == team
            else float(latest_row["elo_team2"])
        )
        by_season = []
        for season, grp in t_matches.groupby("season"):
            s_wins = int((grp["winner"] == team).sum())
            by_season.append(
                {
                    "season": int(season),
                    "matches": int(len(grp)),
                    "wins": s_wins,
                    "win_rate": round(s_wins / len(grp), 4),
                }
            )
        team_stats[team] = {
            "team": team,
            "matches": total,
            "wins": wins,
            "losses": total - wins,
            "win_rate": round(wins / total, 4) if total > 0 else 0.0,
            "latest_elo": round(latest_elo, 1),
            "by_season": sorted(by_season, key=lambda x: x["season"]),
        }

    # 2. Head-to-Head analytics
    h2h_records: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"matches": 0, "team_a_wins": 0, "team_b_wins": 0}
    )
    for row in m_df.itertuples(index=False):
        t_a, t_b = sorted([str(row.team1), str(row.team2)])
        key = f"{t_a}__VS__{t_b}"
        h2h_records[key]["team_a"] = t_a
        h2h_records[key]["team_b"] = t_b
        h2h_records[key]["matches"] += 1
        if row.winner == t_a:
            h2h_records[key]["team_a_wins"] += 1
        elif row.winner == t_b:
            h2h_records[key]["team_b_wins"] += 1

    # 3. Venue analytics
    venue_stats: list[dict[str, Any]] = []
    for venue, grp in m_df.groupby("venue"):
        chased_wins = int(grp["win_by_wickets"].notna().sum())
        defended_wins = int(grp["win_by_runs"].notna().sum())
        total = int(len(grp))
        venue_stats.append(
            {
                "venue": str(venue),
                "matches": total,
                "chased_wins": chased_wins,
                "defended_wins": defended_wins,
                "chase_win_rate": round(chased_wins / total, 4) if total > 0 else 0.5,
            }
        )

    # 4. Player analytics (batting + bowling)
    bat_agg = (
        deliveries_df.groupby("batter", as_index=False)
        .agg(
            runs=("runs_batter", "sum"),
            balls=("is_wide", lambda s: int((~s).sum())),
            fours=("runs_batter", lambda s: int((s == 4).sum())),
            sixes=("runs_batter", lambda s: int((s == 6).sum())),
            matches=("match_id", "nunique"),
        )
        .rename(columns={"batter": "player"})
    )
    dismissals = (
        deliveries_df[deliveries_df["is_wicket"] & deliveries_df["player_dismissed"].notna()]
        .groupby("player_dismissed")["match_id"]
        .count()
        .to_dict()
    )

    bowl_df = deliveries_df.copy()
    bowl_df["is_bowler_wicket"] = bowl_df["is_wicket"] & ~bowl_df["wicket_kind"].eq("run out")
    bowl_agg = (
        bowl_df.groupby("bowler", as_index=False)
        .agg(
            runs_conceded=("runs_total", "sum"),
            legal_balls=("is_wide", lambda s: int((~s).sum())),
            wickets=("is_bowler_wicket", "sum"),
            matches_bowled=("match_id", "nunique"),
        )
        .rename(columns={"bowler": "player"})
    )

    players_merged = pd.merge(bat_agg, bowl_agg, on="player", how="outer").fillna(0)
    player_stats: list[dict[str, Any]] = []
    for r in players_merged.itertuples(index=False):
        outs = int(dismissals.get(r.player, 0))
        runs = int(r.runs)
        balls = int(r.balls)
        legal_balls = int(r.legal_balls)
        runs_conceded = int(r.runs_conceded)
        wkts = int(r.wickets)
        player_stats.append(
            {
                "player": str(r.player),
                "matches": int(max(r.matches, r.matches_bowled)),
                "runs": runs,
                "balls_faced": balls,
                "batting_average": round(runs / outs, 2) if outs > 0 else float(runs),
                "strike_rate": round((runs * 100.0) / balls, 2) if balls > 0 else 0.0,
                "fours": int(r.fours),
                "sixes": int(r.sixes),
                "wickets": wkts,
                "overs_bowled": round(legal_balls / 6.0, 1),
                "economy": (
                    round((runs_conceded * 6.0) / legal_balls, 2) if legal_balls > 0 else 0.0
                ),
            }
        )
    player_stats.sort(key=lambda x: (x["runs"] + x["wickets"] * 20), reverse=True)

    return {
        "teams": team_stats,
        "head_to_head": dict(h2h_records),
        "venues": sorted(venue_stats, key=lambda x: x["matches"], reverse=True),
        "players": player_stats,
    }


def export_analytics_artifacts(
    matches_df: pd.DataFrame,
    deliveries_df: pd.DataFrame,
    output_dir: Path,
) -> dict[str, Path]:
    """Write precomputed analytics JSON files and historical_matches.parquet."""
    analytics_dir = output_dir / "analytics"
    analytics_dir.mkdir(parents=True, exist_ok=True)
    tables = compute_analytics_tables(matches_df, deliveries_df)

    paths: dict[str, Path] = {}
    for key in ("teams", "head_to_head", "venues", "players"):
        p = analytics_dir / f"{key}.json"
        p.write_text(json.dumps(tables[key], indent=2), encoding="utf-8")
        paths[key] = p

    hist_cols = [
        "match_id",
        "season",
        "match_date",
        "team1",
        "team2",
        "venue",
        "city",
        "toss_winner",
        "toss_decision",
        "winner",
        "result",
        "is_dls",
        "is_super_over_match",
        "win_by_runs",
        "win_by_wickets",
    ]
    hist_path = analytics_dir / "historical_matches.parquet"
    matches_df[hist_cols].to_parquet(hist_path, index=False)
    paths["historical_matches"] = hist_path
    return paths
