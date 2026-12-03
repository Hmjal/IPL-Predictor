# Interview & Resume Guide — IPL AI Win Predictor

---

## 1. Two-Minute Project Explanation
> "I built **IPL AI Win Predictor**, an end-to-end machine learning web application that predicts pre-match, post-toss, and ball-by-ball second-innings IPL win probabilities with SHAP explainability and prediction tracking.
>
> Because cricket datasets are prone to subtle data leakage, I engineered all pre-match features—Elo ratings with seasonal decay, rolling team form, head-to-head, and venue records—strictly point-in-time using only matches prior to the target date, and verified this with automated leakage tests. I also separated offline training in Google Colab from online serving in Docker Compose: FastAPI loads checksum-verified models and precomputed analytics once at startup, returns `503 MODEL_UNAVAILABLE` if artifacts are missing instead of fabricating outputs, and logs prediction history to MongoDB with graceful degradation if the database is down."

---

## 2. Technical Deep Dive & Likely Interview Questions

1. **How did you prevent data leakage?**
   - Strict chronological splits (`2008–2022` train, `2023–2024` val, `2025–2026` test).
   - Point-in-time state updates happen only *after* each `match_date` finishes (so same-day double-headers don't leak into each other).
   - Match-level grouping for live chase deliveries so no match appears in two splits.
   - Automated `pytest` leakage tests that delete all future matches after match $M$ and assert identical features.

2. **Why separate training (Colab) from serving (Docker)?**
   - Keeps the production API image lean (CPU-only inference, no Optuna/training bloat) and fits comfortably on an 8 GB RAM laptop alongside MongoDB and Nginx.

3. **How do you handle missing models or MongoDB downtime?**
   - Missing or checksum-mismatched artifacts return `503 MODEL_UNAVAILABLE` (never fabricated probabilities).
   - If MongoDB is unreachable, predictions still succeed (`history_saved: false`) while `/history` reports unavailable.

4. **Why group SHAP values by feature family?**
   - High-cardinality categoricals (teams/venues) fragment individual SHAP values; grouping by family (Team Strength, Recent Form, Pressure, Scoring Rate) gives clear, honest explanations with an explicit "attribution is not causation" disclaimer.

5. **What are the honest limitations?**
   - Pre-match T20 outcomes are noisy (~1,234 matches), so pre-match models only modestly outperform Elo/home baselines; the 2023 Impact Player rule shifted scoring distributions; DLS matches are excluded from live chase training.

---

## 3. Resume Bullet Point Templates
> **Note**: Fill in the `<PLACEHOLDER>` values **only** with the exact numbers from your exported `ml/artifacts/*/metrics.json` after running Google Colab tomorrow.

- Built **IPL AI Win Predictor**, a full-stack ML system (FastAPI, React 18, TypeScript, MongoDB 7, Docker) predicting pre-match and ball-by-ball chase probabilities across **1,234 IPL matches (2008–2026)** with **0% data leakage** verified by automated point-in-time tests.
- Trained and calibrated XGBoost/LightGBM/CatBoost models in Google Colab with Optuna tuning, achieving **`<LIVE_ROC_AUC>` ROC-AUC** and **`<LIVE_BRIER>` Brier score** on the untouched 2025–2026 test set (vs **`<BASELINE_AUC>`** score-based baseline), with grouped SHAP explanations.
- Engineered fault-tolerant serving with SHA-256 artifact verification, `503 MODEL_UNAVAILABLE` safeguards, graceful MongoDB fallback, and GitHub Actions CI.
