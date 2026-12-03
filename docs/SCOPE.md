# Project Scope & Tiered Delivery Plan

Features are divided into three tiers and will be built strictly in order: **Tier 1 -> Tier 2 -> Tier 3 (only if requested)**.

---

## Tier 1 — Core MVP (Build First)
Focuses on the end-to-end prediction experience, explainability, simulation, and honest model reporting.

| Feature / Page | Description | Est. Effort |
| :--- | :--- | :--- |
| **Home** | Overview of IPL AI Win Predictor, quick navigation to Pre-Match & Live predictors, current model status badge. | 0.5 day |
| **Pre-Match Prediction** | Select Team A, Team B, Venue, plus optional **Post-Toss** toggle (toss winner & decision). Returns calibrated win probabilities, confidence, and SHAP feature-family explanation. | 1.5 days |
| **Live Match Prediction** | Second-innings chase predictor: manual match-state input (batting/bowling team, venue, target, score, overs, wickets, recent momentum), clearly labelled **Simulation Mode** (replay historical/synthetic chases ball-by-ball), and an optional live API adapter disabled unless an API key is configured. | 2 days |
| **Match Simulator** | Interactive "what-if" scenario explorer (e.g., adjust wickets lost, required run rate, or toss outcome) showing live probability shifts via the API. | 1 day |
| **Model Performance** | Displays real `metrics.json` results: accuracy, precision, recall, F1, ROC-AUC, log loss, Brier score, confusion matrix, calibration curve, model comparison table, and baseline comparisons (Elo, home, toss, score-based). | 1 day |
| **About** | Project architecture, data sources (Cricsheet/Kaggle), franchise mapping rules, Impact Player era note, and honest model limitations. | 0.5 day |

**Tier 1 Total Estimate**: ~6.5 days

---

## Tier 2 — Analytics & Persistence
Adds historical exploration, player/team intelligence, and MongoDB-backed prediction tracking.

| Feature / Page | Description | Est. Effort |
| :--- | :--- | :--- |
| **Team Analytics** | Precomputed franchise win rates, home/away splits, batting/bowling trends, and Elo progression over seasons. | 1 day |
| **Head-to-Head** | Franchise vs. franchise historical record, venue breakdown, and recent form comparison. | 1 day |
| **Historical Matches** | Searchable/filterable archive of canonical IPL matches with DLS/Super Over badges and scorecard summaries. | 1 day |
| **Prediction History** | MongoDB-backed log of past predictions (inputs, outputs, model version, timestamp, explanation summary), filterable with an endpoint to record actual match results and an accuracy-over-time chart computed only from recorded results. | 1.5 days |
| **Player Analytics** | Batting average, strike rate, bowling economy, recent form, and side-by-side player comparison (supporting optional Playing XI selection). | 1.5 days |

**Tier 2 Total Estimate**: ~6 days

---

## Tier 3 — Optional Extensions (Only If Requested)

| Feature / Page | Description | Est. Effort |
| :--- | :--- | :--- |
| **Admin Dashboard** | Read-only system health, artifact checksums, and DB status protected by an API key (`X-Admin-Key`). | 1 day |
| **Cloud Deployment** | Free-tier hosting setup (static frontend + container API + MongoDB Atlas) with environment checklists. | 1 day |

**Tier 3 Total Estimate**: ~2 days (deferred unless explicitly requested)
