"""Cleaning, standardisation, deduplication, and quality reporting for IPL data."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)

PREPROCESSING_DIR = Path(__file__).resolve().parent


def load_team_map(path: Path | None = None) -> dict[str, str]:
    """Load editable team standardisation mapping from JSON."""
    map_path = path or (PREPROCESSING_DIR / "team_map.json")
    raw = json.loads(map_path.read_text(encoding="utf-8"))
    return {k: v for k, v in raw.items() if not k.startswith("_")}


def load_venue_map(path: Path | None = None) -> tuple[dict[str, str], dict[str, str]]:
    """Load editable venue and city standardisation mappings from JSON."""
    map_path = path or (PREPROCESSING_DIR / "venue_map.json")
    raw = json.loads(map_path.read_text(encoding="utf-8"))
    return raw.get("venues", {}), raw.get("cities", {})


def standardize_team(name: Any, team_map: dict[str, str]) -> Any:
    """Map raw team name to canonical franchise name."""
    if pd.isna(name):
        return name
    key = str(name).strip()
    return team_map.get(key, key)


def standardize_venue(venue: Any, venue_map: dict[str, str]) -> Any:
    """Map raw venue name to canonical stadium name."""
    if pd.isna(venue):
        return venue
    key = str(venue).strip()
    return venue_map.get(key, key)


def standardize_city(city: Any, city_map: dict[str, str]) -> Any:
    """Map raw city name to canonical city name."""
    if pd.isna(city):
        return city
    key = str(city).strip()
    return city_map.get(key, key)


def deduplicate_matches(matches_df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """
    Deduplicate matches by match_id and by (match_date, frozenset(team1, team2), venue).
    Returns deduplicated DataFrame and removal counts.
    """
    before_count = len(matches_df)
    df = matches_df.drop_duplicates(subset=["match_id"], keep="first").copy()
    after_id_dedup = len(df)

    # Composite key independent of team1/team2 ordering
    df["_team_pair"] = df.apply(
        lambda r: "|".join(sorted([str(r["team1"]), str(r["team2"])])), axis=1
    )
    df = df.drop_duplicates(subset=["match_date", "_team_pair", "venue"], keep="first").drop(
        columns=["_team_pair"]
    )
    after_composite_dedup = len(df)

    stats = {
        "rows_before": before_count,
        "dropped_duplicate_match_id": before_count - after_id_dedup,
        "dropped_duplicate_date_teams_venue": after_id_dedup - after_composite_dedup,
        "rows_after": after_composite_dedup,
    }
    logger.info("Deduplication: %s", stats)
    return df, stats


def crosscheck_with_kaggle(
    matches_df: pd.DataFrame,
    kaggle_df: pd.DataFrame | None,
    team_map: dict[str, str],
    venue_map: dict[str, str],
) -> dict[str, Any]:
    """
    Cross-check older seasons against Kaggle dataset by (date, teams, venue).
    Never concatenates rows blindly.
    """
    if kaggle_df is None or kaggle_df.empty:
        return {"kaggle_present": False, "kaggle_rows": 0, "matched_in_cricsheet": 0}

    kdf = kaggle_df.copy()
    date_col = "date" if "date" in kdf.columns else "match_date"
    kdf["_date"] = pd.to_datetime(kdf[date_col], errors="coerce").dt.strftime("%Y-%m-%d")
    kdf["_t1"] = kdf["team1"].map(lambda x: standardize_team(x, team_map))
    kdf["_t2"] = kdf["team2"].map(lambda x: standardize_team(x, team_map))
    kdf["_venue"] = kdf["venue"].map(lambda x: standardize_venue(x, venue_map))
    kdf["_pair"] = kdf.apply(lambda r: "|".join(sorted([str(r["_t1"]), str(r["_t2"])])), axis=1)

    cric_keys = set(
        zip(
            matches_df["match_date"].astype(str),
            matches_df.apply(
                lambda r: "|".join(sorted([str(r["team1"]), str(r["team2"])])), axis=1
            ),
        )
    )
    k_keys = list(zip(kdf["_date"].astype(str), kdf["_pair"]))
    matched = sum(1 for k in k_keys if k in cric_keys)
    return {
        "kaggle_present": True,
        "kaggle_rows": int(len(kdf)),
        "matched_in_cricsheet": int(matched),
        "kaggle_only_unmatched": int(len(kdf) - matched),
    }


def clean_dataset(
    matches_df: pd.DataFrame,
    deliveries_df: pd.DataFrame,
    team_map: dict[str, str] | None = None,
    venue_map: dict[str, str] | None = None,
    city_map: dict[str, str] | None = None,
    kaggle_df: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """
    Apply all data standardisation, exclusion, flagging, and deduplication rules.
    Logs row counts before and after every step and returns a quality report.
    """
    t_map = team_map if team_map is not None else load_team_map()
    default_venues, default_cities = load_venue_map()
    v_map = venue_map if venue_map is not None else default_venues
    c_map = city_map if city_map is not None else default_cities

    cleaning_log: list[dict[str, Any]] = []
    m_df = matches_df.copy()
    d_df = deliveries_df.copy()

    # 1. Standardise team, venue, and city names
    raw_teams = sorted(set(m_df["team1"].dropna()).union(set(m_df["team2"].dropna())))
    raw_venues = sorted(set(m_df["venue"].dropna()))

    for col in ["team1", "team2", "toss_winner", "winner", "eliminator"]:
        if col in m_df.columns:
            m_df[col] = m_df[col].map(lambda x: standardize_team(x, t_map))
    m_df["venue"] = m_df["venue"].map(lambda x: standardize_venue(x, v_map))
    m_df["city"] = m_df["city"].map(lambda x: standardize_city(x, c_map))

    for col in ["batting_team", "bowling_team"]:
        if col in d_df.columns:
            d_df[col] = d_df[col].map(lambda x: standardize_team(x, t_map))

    canonical_teams = sorted(set(m_df["team1"].dropna()).union(set(m_df["team2"].dropna())))
    unmapped_teams = [t for t in raw_teams if t not in t_map]
    unmapped_venues = [v for v in raw_venues if v not in v_map]

    # 2. Deduplicate matches
    m_df, dedup_stats = deduplicate_matches(m_df)
    cleaning_log.append({"step": "deduplicate_matches", **dedup_stats})

    # 3. Special outcome flags
    m_df["is_no_result"] = m_df["result"].eq("no result") | m_df["winner"].isna()
    m_df["is_dls"] = m_df["method"].fillna("").str.upper().eq("D/L")
    m_df["is_super_over_match"] = m_df["result"].eq("tie")
    m_df["is_impact_player_era"] = m_df["season"].astype(int) >= 2023

    # Exclude no-result/abandoned matches from training-eligible matches
    before_nr = len(m_df)
    no_result_count = int(m_df["is_no_result"].sum())
    m_df["exclude_from_training"] = m_df["is_no_result"]
    # Keep historical rows in matches_df with exclude_from_training=True, or filter?
    # Master prompt: "Exclude no-result and abandoned matches from training."
    # We filter them out of clean training matches and log counts, and drop their deliveries.
    m_clean = m_df[~m_df["is_no_result"]].copy()
    after_nr = len(m_clean)
    cleaning_log.append(
        {
            "step": "exclude_no_result_abandoned",
            "rows_before": before_nr,
            "excluded": no_result_count,
            "rows_after": after_nr,
        }
    )

    # Sort chronologically
    m_clean = m_clean.sort_values(["match_date", "match_id"]).reset_index(drop=True)

    # Filter deliveries to valid clean matches & exclude Super Over deliveries from live features
    valid_ids = set(m_clean["match_id"])
    d_before = len(d_df)
    d_df = d_df[d_df["match_id"].isin(valid_ids)].copy()
    d_after_match_filter = len(d_df)
    cleaning_log.append(
        {
            "step": "filter_deliveries_to_clean_matches",
            "rows_before": d_before,
            "excluded": d_before - d_after_match_filter,
            "rows_after": d_after_match_filter,
        }
    )

    super_over_deliveries = int(d_df["is_super_over"].sum()) if not d_df.empty else 0
    d_clean = d_df[~d_df["is_super_over"]].copy().reset_index(drop=True)
    cleaning_log.append(
        {
            "step": "exclude_super_over_deliveries",
            "rows_before": d_after_match_filter,
            "excluded": super_over_deliveries,
            "rows_after": len(d_clean),
        }
    )

    # Kaggle cross-check summary
    kaggle_summary = crosscheck_with_kaggle(m_clean, kaggle_df, t_map, v_map)

    matches_per_season = {
        str(k): int(v)
        for k, v in m_clean.groupby("season")["match_id"].count().sort_index().items()
    }
    missing_values_matches = {col: int(m_clean[col].isna().sum()) for col in m_clean.columns}
    missing_values_deliveries = {col: int(d_clean[col].isna().sum()) for col in d_clean.columns}

    quality_report: dict[str, Any] = {
        "total_raw_matches": int(len(matches_df)),
        "total_clean_matches": int(len(m_clean)),
        "total_clean_deliveries": int(len(d_clean)),
        "seasons_covered": sorted([int(s) for s in m_clean["season"].unique()]),
        "date_range": {
            "min": str(m_clean["match_date"].min()) if not m_clean.empty else None,
            "max": str(m_clean["match_date"].max()) if not m_clean.empty else None,
        },
        "matches_per_season": matches_per_season,
        "counts": {
            "no_result_or_abandoned_excluded": no_result_count,
            "dls_matches_retained_flagged": int(m_clean["is_dls"].sum()),
            "super_over_matches": int(m_clean["is_super_over_match"].sum()),
            "super_over_deliveries_excluded": super_over_deliveries,
            "impact_player_era_matches": int(m_clean["is_impact_player_era"].sum()),
            "duplicate_match_ids_after": int(m_clean["match_id"].duplicated().sum()),
        },
        "canonical_teams": canonical_teams,
        "unmapped_teams": unmapped_teams,
        "unmapped_venues": unmapped_venues,
        "missing_values_matches": missing_values_matches,
        "missing_values_deliveries": missing_values_deliveries,
        "cleaning_log": cleaning_log,
        "kaggle_crosscheck": kaggle_summary,
    }

    return m_clean, d_clean, quality_report
