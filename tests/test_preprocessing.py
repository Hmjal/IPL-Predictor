"""Unit tests for Phase 3 data standardisation, deduplication, and exclusion rules."""

from __future__ import annotations

import pandas as pd

from ml.preprocessing.cleaner import clean_dataset, load_team_map


def _sample_matches() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "match_id": "m1",
                "season": 2009,
                "match_date": "2009-04-18",
                "team1": "Delhi Daredevils",
                "team2": "Deccan Chargers",
                "venue": "Feroz Shah Kotla",
                "city": "Delhi",
                "toss_winner": "Delhi Daredevils",
                "toss_decision": "bat",
                "winner": "Deccan Chargers",
                "eliminator": None,
                "result": "normal",
                "method": None,
                "win_by_runs": 10,
                "win_by_wickets": None,
                "players_team1": "A|B",
                "players_team2": "C|D",
                "data_source": "cricsheet",
            },
            # Duplicate of m1 with teams swapped and different match_id
            {
                "match_id": "m1_dup",
                "season": 2009,
                "match_date": "2009-04-18",
                "team1": "Deccan Chargers",
                "team2": "Delhi Daredevils",
                "venue": "Feroz Shah Kotla",
                "city": "Delhi",
                "toss_winner": "Delhi Daredevils",
                "toss_decision": "bat",
                "winner": "Deccan Chargers",
                "eliminator": None,
                "result": "normal",
                "method": None,
                "win_by_runs": 10,
                "win_by_wickets": None,
                "players_team1": "C|D",
                "players_team2": "A|B",
                "data_source": "cricsheet",
            },
            # No-result match (must be excluded)
            {
                "match_id": "m2_nr",
                "season": 2019,
                "match_date": "2019-04-30",
                "team1": "Royal Challengers Bangalore",
                "team2": "Rajasthan Royals",
                "venue": "M Chinnaswamy Stadium",
                "city": "Bangalore",
                "toss_winner": "Rajasthan Royals",
                "toss_decision": "field",
                "winner": None,
                "eliminator": None,
                "result": "no result",
                "method": None,
                "win_by_runs": None,
                "win_by_wickets": None,
                "players_team1": "",
                "players_team2": "",
                "data_source": "cricsheet",
            },
            # Super Over tie match in Impact Player era (2023+)
            {
                "match_id": "m3_so",
                "season": 2023,
                "match_date": "2023-04-10",
                "team1": "Kings XI Punjab",
                "team2": "Sunrisers Hyderabad",
                "venue": "Rajiv Gandhi International Stadium",
                "city": "Hyderabad",
                "toss_winner": "Sunrisers Hyderabad",
                "toss_decision": "field",
                "winner": "Punjab Kings",
                "eliminator": "Kings XI Punjab",
                "result": "tie",
                "method": "D/L",
                "win_by_runs": None,
                "win_by_wickets": None,
                "players_team1": "",
                "players_team2": "",
                "data_source": "cricsheet",
            },
        ]
    )


def _sample_deliveries() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "match_id": "m1",
                "inning": 1,
                "is_super_over": False,
                "over": 0,
                "ball": 1,
                "batting_team": "Delhi Daredevils",
                "bowling_team": "Deccan Chargers",
                "batter": "A",
                "bowler": "C",
                "non_striker": "B",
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
            {
                "match_id": "m2_nr",
                "inning": 1,
                "is_super_over": False,
                "over": 0,
                "ball": 1,
                "batting_team": "Royal Challengers Bangalore",
                "bowling_team": "Rajasthan Royals",
                "batter": "X",
                "bowler": "Y",
                "non_striker": "Z",
                "runs_batter": 1,
                "runs_extras": 0,
                "runs_total": 1,
                "extras_type": "",
                "is_wide": False,
                "is_noball": False,
                "is_wicket": False,
                "player_dismissed": None,
                "wicket_kind": None,
            },
            {
                "match_id": "m3_so",
                "inning": 2,
                "is_super_over": False,
                "over": 19,
                "ball": 6,
                "batting_team": "Kings XI Punjab",
                "bowling_team": "Sunrisers Hyderabad",
                "batter": "P",
                "bowler": "Q",
                "non_striker": "R",
                "runs_batter": 2,
                "runs_extras": 0,
                "runs_total": 2,
                "extras_type": "",
                "is_wide": False,
                "is_noball": False,
                "is_wicket": False,
                "player_dismissed": None,
                "wicket_kind": None,
            },
            {
                "match_id": "m3_so",
                "inning": 3,
                "is_super_over": True,
                "over": 0,
                "ball": 1,
                "batting_team": "Kings XI Punjab",
                "bowling_team": "Sunrisers Hyderabad",
                "batter": "P",
                "bowler": "Q",
                "non_striker": "R",
                "runs_batter": 6,
                "runs_extras": 0,
                "runs_total": 6,
                "extras_type": "",
                "is_wide": False,
                "is_noball": False,
                "is_wicket": False,
                "player_dismissed": None,
                "wicket_kind": None,
            },
        ]
    )


def test_team_map_rules() -> None:
    t_map = load_team_map()
    assert t_map["Delhi Daredevils"] == "Delhi Capitals"
    assert t_map["Kings XI Punjab"] == "Punjab Kings"
    assert t_map["Royal Challengers Bangalore"] == "Royal Challengers Bengaluru"
    assert t_map["Rising Pune Supergiant"] == t_map["Rising Pune Supergiants"]
    assert t_map["Deccan Chargers"] == "Deccan Chargers"
    assert t_map["Deccan Chargers"] != t_map["Sunrisers Hyderabad"]


def test_clean_dataset_dedup_exclusions_and_flags() -> None:
    m_clean, d_clean, report = clean_dataset(_sample_matches(), _sample_deliveries())

    # m1_dup deduplicated, m2_nr excluded -> 2 matches remain (m1, m3_so)
    assert len(m_clean) == 2
    assert report["counts"]["duplicate_match_ids_after"] == 0
    assert report["counts"]["no_result_or_abandoned_excluded"] == 1

    # Team names standardised
    assert set(m_clean["team1"]) == {"Delhi Capitals", "Punjab Kings"}
    assert "Deccan Chargers" in set(m_clean["team2"])
    assert "Sunrisers Hyderabad" in set(m_clean["team2"])

    # DLS, Super Over, Impact Player flags
    m3 = m_clean.loc[m_clean["match_id"] == "m3_so"].iloc[0]
    assert bool(m3["is_dls"]) is True
    assert bool(m3["is_super_over_match"]) is True
    assert bool(m3["is_impact_player_era"]) is True

    # Deliveries from no-result match and Super Over deliveries excluded
    assert len(d_clean) == 2
    assert set(d_clean["match_id"]) == {"m1", "m3_so"}
    assert not d_clean["is_super_over"].any()
