# Feature Engineering Guide — IPL AI Win Predictor

All features are defined in [feature_schema.json](file:///c:/Users/jadha/ipl/ml/feature_engineering/feature_schema.json) (`schema_version: 1.0.0`).

---

## 1. Point-in-Time Guarantee (Zero Leakage)
- Every pre-match feature for match $M$ is computed **strictly from matches with `match_date < M.match_date`**.
- Same-day double-headers share the same pre-day state and only update ratings/rolling windows after all matches on that date are recorded.
- Chronological splits: **Train (2008–2022)**, **Validation (2023–2024)**, **Test (2025–2026)**.

---

## 2. Pre-Match & Post-Toss Features

| Feature | Family | Plain-Language Explanation |
| :--- | :--- | :--- |
| `elo_team1`, `elo_team2`, `elo_diff` | Team Strength | Elo-style ratings starting at 1500 (`K=24`), updated after each match and decayed 25% toward 1500 between seasons. |
| `team1_recent_win_rate_5`, `_10` | Recent Form | Win rate of Team 1 (and Team 2) over their last 5 and 10 completed matches before the match date. |
| `h2h_team1_win_rate` | Head-to-Head | Historical win rate of Team 1 against Team 2 prior to the match date. |
| `venue_chase_win_rate` | Venue Context | Historical fraction of matches won by the chasing team at this stadium prior to the match date. |
| `team1_venue_win_rate`, `team2_venue_win_rate` | Venue Context | Each team's prior win rate at this specific stadium. |
| `team1_home_advantage`, `team2_home_advantage` | Venue Context | `1` if the match city is the franchise's home city, else `0`. |
| `team1_avg_runs_for_5`, `_against_5` | Batting / Bowling Strength | Average runs scored and conceded by each team over their last 5 prior matches. |
| `xi_team1_avg_runs`, `_avg_wickets` | Playing XI (Optional) | Average recent runs/wickets per player across the selected XI from prior matches only. |
| `is_impact_player_era` | Era Context | `1` for seasons 2023 onward (Impact Player rule active), else `0`. |
| `toss_winner_is_team1`, `toss_decision_field` | Toss Context (Post-Toss) | Whether Team 1 won the toss and whether the toss winner chose to field first. |

---

## 3. Live Second-Innings Chase Features
Computed ball-by-ball for non-DLS matches (DLS matches are excluded because the target is revised mid-match). All deliveries from a single match remain in the same chronological split.

| Feature | Family | Plain-Language Explanation |
| :--- | :--- | :--- |
| `batting_team`, `bowling_team`, `venue` | Context | Canonical chasing team, defending team, and stadium. |
| `target` | Chase Target | First-innings total + 1. |
| `runs_left`, `balls_left` | Chase Progress | Runs remaining to win and legal deliveries remaining out of 120. |
| `wickets_left` | Resources | Wickets remaining (`10 - wickets_lost`). |
| `current_run_rate`, `required_run_rate` | Scoring Rate | Current runs per over vs. required runs per over. |
| `runs_last_12_balls`, `runs_last_30_balls`, `wickets_last_30_balls` | Momentum | Runs scored and wickets lost in the last 12 and 30 deliveries. |
| `rrr_minus_crr` | Pressure | Gap between required run rate and current run rate (positive = batting side behind). |
| `balls_per_required_boundary` | Pressure | Legal balls remaining divided by boundaries (`4`s) needed to reach the target. |
| `is_impact_player_era` | Era Context | `1` for seasons 2023 onward. |
