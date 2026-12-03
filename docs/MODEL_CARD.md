# Model Card — IPL AI Win Predictor

## 1. Model Overview
- **Task**: Binary win-probability estimation for IPL matches:
  1. **Pre-Match** (`pre_match`): Predicts `P(team1 wins)` before the toss.
  2. **Post-Toss** (`post_toss`): Adds `toss_winner` and `toss_decision`.
  3. **Live Second-Innings Chase** (`live_chase`): Predicts `P(chasing team wins)` ball-by-ball.
- **Training Data**: Cricsheet IPL ball-by-ball JSON (`2008-04-18` to `2026-05-31`, 1,234 clean matches after excluding 9 no-result/abandoned matches; 294,729 clean deliveries after excluding Super Overs).
- **Splitting Strategy**:
  - Train: 2008–2022 (946 matches)
  - Validation: 2023–2024 (144 matches)
  - Test (untouched): 2025–2026 (144 matches)
- **Calibration**: Isotonic or Platt (`sigmoid`) calibration evaluated via Brier score and 10-bin calibration curves.

---

## 2. Intended Use & Out-of-Scope Use
- **Intended**: Educational sports analytics, B.Tech IT portfolio demonstration, and scenario exploration.
- **Out-of-Scope**: Real-money betting, gambling, or automated wagering.

---

## 3. Honest Limitations
1. **High Pre-Match Variance**: T20 cricket outcomes are inherently noisy; pre-match models trained on ~1,200 matches typically show only modest improvements over simple Elo or home-advantage baselines.
2. **Impact Player Rule (2023+)**: Introduced in IPL 2023, changing scoring rates and team depth. Captured via `is_impact_player_era`, but older seasons (2008–2022) follow different tactical dynamics.
3. **DLS Exclusion in Live Model**: Matches decided by Duckworth-Lewis-Stern (23 matches) are excluded from live chase training because targets are revised mid-innings.
4. **SHAP Attribution != Causation**: Feature-family SHAP values explain how input features shifted the model's log-odds, not real-world causal effects.
5. **No Live Scraping**: Live chase predictions rely on manual input or clearly labelled simulation mode unless an official API key is configured.
