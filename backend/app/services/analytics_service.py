"""In-memory analytics service for teams, venues, players, and historical matches."""

from __future__ import annotations

from typing import Any

from app.ml.model_loader import ModelRegistry
from app.schemas.common import CANONICAL_TEAMS


def list_teams(registry: ModelRegistry) -> list[dict[str, Any]]:
    """Return all canonical teams with precomputed stats if loaded."""
    result: list[dict[str, Any]] = []
    for team in CANONICAL_TEAMS:
        if team in registry.analytics_teams:
            result.append(registry.analytics_teams[team])
        else:
            result.append({"team": team, "matches": 0, "wins": 0, "losses": 0, "win_rate": 0.0})
    return result


def get_head_to_head(registry: ModelRegistry, team_a: str, team_b: str) -> dict[str, Any]:
    """Return head-to-head summary for two franchises."""
    t_1, t_2 = sorted([team_a, team_b])
    key = f"{t_1}__VS__{t_2}"
    rec = registry.analytics_h2h.get(key)
    if not rec:
        return {"team_a": t_1, "team_b": t_2, "matches": 0, "team_a_wins": 0, "team_b_wins": 0}
    return rec


def list_venues(registry: ModelRegistry) -> list[dict[str, Any]]:
    """Return precomputed venue analytics."""
    return registry.analytics_venues


def list_players(
    registry: ModelRegistry,
    search: str | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Return precomputed player analytics filtered by optional search query."""
    players = registry.analytics_players
    if search:
        q = search.strip().lower()
        players = [p for p in players if q in str(p.get("player", "")).lower()]
    return players[:limit]


def list_historical_matches(
    registry: ModelRegistry,
    season: int | None = None,
    team: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    """Return paginated historical matches from in-memory Parquet."""
    df = registry.historical_matches
    if df.empty:
        return {"total": 0, "items": []}

    filtered = df
    if season is not None:
        filtered = filtered[filtered["season"] == season]
    if team:
        filtered = filtered[(filtered["team1"] == team) | (filtered["team2"] == team)]

    filtered = filtered.sort_values(["match_date", "match_id"], ascending=[False, False])
    total = int(len(filtered))
    page = filtered.iloc[offset : offset + limit].where(lambda d: d.notna(), None)
    return {"total": total, "items": page.to_dict(orient="records")}
