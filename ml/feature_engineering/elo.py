"""Point-in-time Elo-style team rating system with between-season decay."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import pandas as pd

INITIAL_ELO = 1500.0
DEFAULT_K_FACTOR = 24.0
DEFAULT_SEASON_DECAY = 0.75


@dataclass
class EloConfig:
    """Configuration for Elo rating updates and seasonal mean-reversion."""

    initial_rating: float = INITIAL_ELO
    k_factor: float = DEFAULT_K_FACTOR
    season_decay: float = DEFAULT_SEASON_DECAY


def expected_score(rating_a: float, rating_b: float) -> float:
    """Return expected win probability for team A against team B."""
    return 1.0 / (1.0 + 10.0 ** ((rating_b - rating_a) / 400.0))


def compute_point_in_time_elo(
    matches_df: pd.DataFrame,
    config: EloConfig | None = None,
) -> pd.DataFrame:
    """
    Compute pre-match Elo ratings for every match in chronological order.

    POINT-IN-TIME RULE:
    Ratings used for match M are computed strictly from matches with
    `match_date < M.match_date`. Same-day matches share the same pre-day ratings
    and are applied to the rating state only after all matches on that date are scored.
    """
    cfg = config or EloConfig()
    if matches_df.empty:
        return pd.DataFrame(columns=["match_id", "elo_team1", "elo_team2", "elo_diff"])

    df = matches_df.sort_values(["match_date", "match_id"]).reset_index(drop=True)
    ratings: dict[str, float] = defaultdict(lambda: cfg.initial_rating)
    current_season: int | None = None
    rows: list[dict[str, float | str]] = []

    for match_date, day_group in df.groupby("match_date", sort=True):
        _ = match_date
        # Apply between-season decay once when entering a new season
        day_season = int(day_group["season"].iloc[0])
        if current_season is not None and day_season > current_season:
            for team in list(ratings.keys()):
                ratings[team] = cfg.initial_rating + cfg.season_decay * (
                    ratings[team] - cfg.initial_rating
                )
        current_season = day_season

        # Snapshot ratings BEFORE any match on this date is updated
        pending_updates: list[tuple[str, str, float, float, float]] = []
        for row in day_group.itertuples(index=False):
            t1 = str(row.team1)
            t2 = str(row.team2)
            r1 = float(ratings[t1])
            r2 = float(ratings[t2])
            rows.append(
                {
                    "match_id": str(row.match_id),
                    "elo_team1": r1,
                    "elo_team2": r2,
                    "elo_diff": r1 - r2,
                }
            )
            winner = getattr(row, "winner", None)
            if pd.notna(winner) and winner in (t1, t2):
                s1 = 1.0 if winner == t1 else 0.0
                pending_updates.append((t1, t2, r1, r2, s1))

        # Update ratings AFTER all matches on match_date have been recorded
        for t1, t2, r1, r2, s1 in pending_updates:
            e1 = expected_score(r1, r2)
            delta = cfg.k_factor * (s1 - e1)
            ratings[t1] = r1 + delta
            ratings[t2] = r2 - delta

    return pd.DataFrame(rows)
