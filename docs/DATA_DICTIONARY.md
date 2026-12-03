# Data Dictionary — IPL AI Win Predictor

Schema of the cleaned Parquet tables in `ml/datasets/processed/`.

---

## 1. `matches.parquet` (1,234 rows)

| Column | Type | Nullable | Description |
| :--- | :--- | :---: | :--- |
| `match_id` | string | No | Canonical Cricsheet match identifier (unique). |
| `season` | int64 | No | IPL season year (2008–2026). |
| `match_date` | string | No | Match start date (`YYYY-MM-DD`), used for chronological ordering and point-in-time cutoffs. |
| `team1` | string | No | Canonical franchise name of Team 1. |
| `team2` | string | No | Canonical franchise name of Team 2. |
| `venue` | string | No | Canonical stadium name (`venue_map.json`). |
| `city` | string | Yes | Canonical city name (51 nulls in Cricsheet metadata). |
| `toss_winner` | string | No | Canonical franchise winning the toss. |
| `toss_decision` | string | No | Toss decision (`bat` or `field`). |
| `winner` | string | No | Canonical winning franchise (Super Over winner for tied matches). |
| `eliminator` | string | Yes | Super Over winner when `result == "tie"`. |
| `result` | string | No | `"normal"` or `"tie"` (`"no result"` matches are excluded). |
| `method` | string | Yes | `"D/L"` when Duckworth-Lewis-Stern was applied. |
| `win_by_runs` | float64 | Yes | Margin of victory in runs (if batting first won). |
| `win_by_wickets` | float64 | Yes | Margin of victory in wickets (if chasing team won). |
| `players_team1` | string | No | Pipe-delimited (`\|`) Playing XI / squad names for Team 1. |
| `players_team2` | string | No | Pipe-delimited (`\|`) Playing XI / squad names for Team 2. |
| `data_source` | string | No | Origin of canonical record (`"cricsheet"`). |
| `is_no_result` | bool | No | Always `False` in clean training matches. |
| `is_dls` | bool | No | `True` if decided by DLS (excluded from live chase training). |
| `is_super_over_match` | bool | No | `True` if decided via Super Over. |
| `is_impact_player_era` | bool | No | `True` for `season >= 2023`. |
| `exclude_from_training` | bool | No | Always `False` in `matches.parquet`. |

---

## 2. `deliveries.parquet` (294,729 rows)

| Column | Type | Nullable | Description |
| :--- | :--- | :---: | :--- |
| `match_id` | string | No | Foreign key to `matches.parquet`. |
| `inning` | int64 | No | Innings number (`1` or `2`; Super Overs `> 2` are excluded). |
| `is_super_over` | bool | No | Always `False` in `deliveries.parquet`. |
| `over` | int64 | No | 0-indexed over number (`0` to `19`). |
| `ball` | int64 | No | Delivery index within the over (includes wides/no-balls). |
| `batting_team` | string | No | Canonical batting franchise. |
| `bowling_team` | string | No | Canonical bowling franchise. |
| `batter` | string | No | Striker name. |
| `bowler` | string | No | Bowler name. |
| `non_striker` | string | No | Non-striker name. |
| `runs_batter` | int64 | No | Runs scored off the bat. |
| `runs_extras` | int64 | No | Extra runs conceded on the delivery. |
| `runs_total` | int64 | No | Total runs scored on the delivery. |
| `extras_type` | string | No | Comma-separated extras type (`wides`, `noballs`, `byes`, `legbyes`, or `""`). |
| `is_wide` | bool | No | `True` if delivery was a wide. |
| `is_noball` | bool | No | `True` if delivery was a no-ball. |
| `is_wicket` | bool | No | `True` if a wicket fell on this delivery. |
| `player_dismissed` | string | Yes | Name of dismissed batter if `is_wicket` is `True`. |
| `wicket_kind` | string | Yes | Dismissal type (e.g., `caught`, `bowled`, `lbw`) if `is_wicket` is `True`. |
