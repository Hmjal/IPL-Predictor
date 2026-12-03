"""Data ingestion utilities for Cricsheet IPL JSON files and optional Kaggle cross-check."""

from __future__ import annotations

import json
import logging
import zipfile
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

import pandas as pd

logger = logging.getLogger(__name__)

CRICSHEET_IPL_JSON_URL = "https://cricsheet.org/downloads/ipl_json.zip"


def normalize_season(raw_season: Any) -> int:
    """Convert Cricsheet season strings (e.g. '2007/08', '2009/10', '2020/21', 2024) to int year."""
    s = str(raw_season).strip()
    if "/" in s:
        # Cricsheet uses '2007/08' for IPL 2008, '2009/10' for IPL 2010, and '2020/21' for IPL 2020
        if s == "2020/21":
            return 2020
        first_year = int(s.split("/")[0])
        return first_year + 1
    return int(s)


def download_cricsheet_zip(dest_dir: Path, force: bool = False) -> Path:
    """Download Cricsheet IPL JSON zip archive if missing or force=True."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    zip_path = dest_dir / "ipl_json.zip"
    if zip_path.exists() and not force:
        logger.info("Using cached Cricsheet archive at %s", zip_path)
        return zip_path

    logger.info("Downloading Cricsheet IPL JSON from %s ...", CRICSHEET_IPL_JSON_URL)
    req = Request(CRICSHEET_IPL_JSON_URL, headers={"User-Agent": "IPL-Win-Predictor/1.0"})
    with urlopen(req, timeout=60) as resp:
        data = resp.read()
    zip_path.write_bytes(data)
    logger.info("Downloaded %d bytes to %s", len(data), zip_path)
    return zip_path


def extract_cricsheet_zip(zip_path: Path, extract_dir: Path) -> list[Path]:
    """Extract JSON match files from Cricsheet zip and return sorted file paths."""
    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(extract_dir)
    json_files = sorted(extract_dir.glob("*.json"))
    logger.info("Found %d Cricsheet JSON match files in %s", len(json_files), extract_dir)
    return json_files


def parse_cricsheet_match(json_path: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Parse a single Cricsheet JSON file into one match dict and delivery dicts."""
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    info = payload.get("info", {})
    match_id = json_path.stem

    dates = info.get("dates", [])
    match_date = str(dates[0]) if dates else None
    season = normalize_season(info.get("season", match_date[:4] if match_date else 0))

    teams = info.get("teams", [])
    team1 = teams[0] if len(teams) > 0 else None
    team2 = teams[1] if len(teams) > 1 else None

    toss = info.get("toss", {})
    outcome = info.get("outcome", {})
    by = outcome.get("by", {})

    # Cricsheet records Super Over winners in outcome.eliminator when outcome.result == "tie"
    result_type = outcome.get("result")  # None (normal), 'tie', 'no result'
    winner = outcome.get("winner")
    eliminator = outcome.get("eliminator")
    if result_type == "tie" and not winner and eliminator:
        winner = eliminator

    players_dict = info.get("players", {})
    players_team1 = players_dict.get(team1, []) if team1 else []
    players_team2 = players_dict.get(team2, []) if team2 else []

    match_row: dict[str, Any] = {
        "match_id": match_id,
        "season": season,
        "match_date": match_date,
        "team1": team1,
        "team2": team2,
        "venue": info.get("venue"),
        "city": info.get("city"),
        "toss_winner": toss.get("winner"),
        "toss_decision": toss.get("decision"),
        "winner": winner,
        "eliminator": eliminator,
        "result": result_type if result_type else "normal",
        "method": outcome.get("method"),
        "win_by_runs": by.get("runs"),
        "win_by_wickets": by.get("wickets"),
        "players_team1": "|".join(players_team1),
        "players_team2": "|".join(players_team2),
        "data_source": "cricsheet",
    }

    delivery_rows: list[dict[str, Any]] = []
    innings = payload.get("innings", [])
    for inning_idx, inning_obj in enumerate(innings, start=1):
        batting_team = inning_obj.get("team")
        bowling_team = team2 if batting_team == team1 else team1
        is_super_over = bool(inning_obj.get("super_over", False) or inning_idx > 2)

        for over_obj in inning_obj.get("overs", []):
            over_num = int(over_obj.get("over", 0))
            for ball_idx, delivery in enumerate(over_obj.get("deliveries", []), start=1):
                runs = delivery.get("runs", {})
                extras = delivery.get("extras", {})
                extras_type = ",".join(sorted(extras.keys())) if extras else ""
                wickets = delivery.get("wickets", [])
                is_wicket = len(wickets) > 0
                player_dismissed = wickets[0].get("player_out") if is_wicket else None
                wicket_kind = wickets[0].get("kind") if is_wicket else None

                delivery_rows.append(
                    {
                        "match_id": match_id,
                        "inning": inning_idx,
                        "is_super_over": is_super_over,
                        "over": over_num,
                        "ball": ball_idx,
                        "batting_team": batting_team,
                        "bowling_team": bowling_team,
                        "batter": delivery.get("batter"),
                        "bowler": delivery.get("bowler"),
                        "non_striker": delivery.get("non_striker"),
                        "runs_batter": int(runs.get("batter", 0)),
                        "runs_extras": int(runs.get("extras", 0)),
                        "runs_total": int(runs.get("total", 0)),
                        "extras_type": extras_type,
                        "is_wide": "wides" in extras,
                        "is_noball": "noballs" in extras,
                        "is_wicket": is_wicket,
                        "player_dismissed": player_dismissed,
                        "wicket_kind": wicket_kind,
                    }
                )

    return match_row, delivery_rows


def load_cricsheet_directory(json_dirs: list[Path]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load all Cricsheet JSON match files from one or more directories."""
    json_files: dict[str, Path] = {}
    for directory in json_dirs:
        if not directory.exists():
            continue
        for path in sorted(directory.glob("*.json")):
            # Incremental override: later directories with same match_id replace earlier
            json_files[path.stem] = path

    matches: list[dict[str, Any]] = []
    deliveries: list[dict[str, Any]] = []
    for path in json_files.values():
        m_row, d_rows = parse_cricsheet_match(path)
        matches.append(m_row)
        deliveries.extend(d_rows)

    matches_df = pd.DataFrame(matches)
    deliveries_df = pd.DataFrame(deliveries)
    return matches_df, deliveries_df


def load_kaggle_crosscheck(kaggle_dir: Path) -> pd.DataFrame | None:
    """Load optional Kaggle matches CSV (patrickb1912) if present for cross-checking."""
    if not kaggle_dir.exists():
        return None
    candidates = list(kaggle_dir.glob("*matches*.csv")) + list(kaggle_dir.glob("*.csv"))
    if not candidates:
        return None
    csv_path = candidates[0]
    logger.info("Loading optional Kaggle cross-check file: %s", csv_path)
    return pd.read_csv(csv_path)
