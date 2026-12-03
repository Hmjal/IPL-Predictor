# System Architecture — IPL AI Win Predictor

## 1. Architectural Overview
The system separates **offline ML training** (Google Colab) from **online inference & serving** (Docker Compose). Containers never train models on startup; instead, the FastAPI backend loads pre-trained, checksum-verified artifacts from a read-only volume at startup and serves predictions, SHAP attributions, and precomputed analytics.

```mermaid
flowchart LR
    subgraph Offline["Google Colab (Offline Training)"]
        CS["Cricsheet IPL Data"] --> ING["Ingestion & Cleaning"]
        KG["Kaggle Cross-Check (<=2020)"] --> ING
        ING --> FE["Point-in-Time Feature Engineering"]
        FE --> TR["Train, Tune (Optuna), Calibrate"]
        TR --> EV["Evaluate & SHAP Explainability"]
        EV --> ART["Export ml/artifacts/ (Models, Schemas, Metrics, Checksums, Analytics)"]
    end

    subgraph Serving["Docker Compose (Local / Serving)"]
        USR["Browser (Mobile / Tablet / Desktop)"] --> NGX["Nginx + React 18 SPA"]
        NGX -- "/api/v1/*" --> API["FastAPI Backend (Python 3.11, Non-Root)"]
        ART -. "Read-Only Volume" .-> API
        API <-- "Prediction History Only" --> MDB["MongoDB 7 (256 MB Cache Limit)"]
    end
```

---

## 2. Data Flows

### 2.1 Training Flow (Google Colab)
1. **Ingest & Standardise**: Load Cricsheet ball-by-ball and match metadata; cross-check older seasons (2008–2020) with Kaggle (`patrickb1912`) by `date + teams + venue`; apply franchise and venue mapping tables; exclude no-result/abandoned matches and handle DLS/Super Over rules.
2. **Point-in-Time Feature Engineering**:
   - **Pre-match & Post-toss**: Compute Elo ratings, rolling team form, head-to-head, venue record, home advantage, prior batting/bowling strength, and optional Playing XI aggregates using **only matches strictly before the target match date**.
   - **Live 2nd-Innings Chase**: Compute target, runs/balls/wickets left, CRR, RRR, rolling 12/30-ball momentum, and pressure indicators (`RRR - CRR`, balls per required boundary).
3. **Train, Tune & Calibrate**: Chronological split (pre-match) and match-grouped split (live chase). Compare Logistic Regression (baseline) against XGBoost, LightGBM, CatBoost (and optional Random Forest) using walk-forward validation and time-boxed Optuna tuning on validation only. Calibrate probabilities (isotonic/Platt) and evaluate on the untouched test set. Refit the selected model on `train + validation` for production export.
4. **Explain & Export**: Compute SHAP `TreeExplainer` attributions grouped by feature family. Export model binaries, preprocessing pipelines, versioned `feature_schema.json`, `metrics.json`, `metadata.json`, SHA-256 checksums, and precomputed Parquet/JSON analytics tables into `ml/artifacts/`.

### 2.2 Serving Flow (Docker Compose)
1. **Startup**: FastAPI loads models, schemas, and precomputed analytics tables once into memory. It verifies SHA-256 checksums and schema compatibility. If any required model artifact is missing or invalid, prediction endpoints return `503 MODEL_UNAVAILABLE` (never fabricated values).
2. **Frontend Request**: Nginx serves the static React 18 build and reverse-proxies `/api/v1/*` to FastAPI (eliminating CORS issues).
3. **Prediction & Explainability**: FastAPI validates inputs with Pydantic v2, builds the exact inference feature vector, runs calibrated prediction + SHAP family attributions, and returns the response with model version metadata.
4. **History Persistence**: FastAPI asynchronously writes the prediction record (inputs, outputs, model version, timestamp, explanation summary, nullable actual result) to MongoDB 7. If MongoDB is unreachable, predictions still succeed while history endpoints report unavailability gracefully.

---

## 3. Service Responsibilities

| Component | Technology | Responsibilities |
| :--- | :--- | :--- |
| **Frontend (`frontend/`)** | React 18, TypeScript, Vite, Tailwind CSS, Recharts, TanStack Query, Framer Motion | Responsive sports-analytics UI (dark/light mode), form validation, probability visualizations, SHAP feature-family panel, simulation mode banner, friendly error/loading states. |
| **Reverse Proxy** | Nginx | Serves static Vite bundle; proxies `/api/v1` to `backend:8000`. |
| **Backend API (`backend/`)** | Python 3.11, FastAPI, Pydantic v2, Uvicorn, PyMongo/Motor | Input validation, structured error handling, request ID logging, startup artifact loading & checksum verification, inference + SHAP, serving precomputed analytics from memory, MongoDB history CRUD. |
| **Database (`mongo`)** | MongoDB 7 | Stores prediction history and actual match outcomes only. WiredTiger cache capped at `256 MB` (`0.25 GB`). |
| **Offline ML (`ml/`)** | pandas, numpy, scikit-learn, XGBoost, LightGBM, CatBoost, SHAP, Optuna, pyarrow | Data ingestion, cleaning, point-in-time feature generation, leakage tests, Colab training notebooks, evaluation, and artifact export. Never installed or run in Docker. |

---

## 4. Technology Decisions & Rationale

| Decision | Choice | Why |
| :--- | :--- | :--- |
| **ML Separation** | Two dependency files (`requirements-train.txt` vs `requirements-api.txt`) | Keeps Docker API image lean (CPU-only wheels, no Optuna/training bloat) for an 8 GB RAM laptop. |
| **Analytics Storage** | Precomputed Parquet/JSON served from memory | Team, player, and H2H stats are static historical aggregates; avoids heavy MongoDB queries and reduces DB memory footprint. |
| **Charting Library** | Recharts only | Prevents bundle bloat from mixing multiple charting libraries (e.g., Plotly + Recharts). |
| **SHAP Strategy** | Native categorical handling + grouped feature families | One-hot encoding teams/venues fragments SHAP values; grouping by feature family produces clear, honest explanations ("attribution is not causation"). |
| **Reverse Proxy** | Nginx `/api/v1` proxy | Avoids CORS configuration issues and hardcoded backend URLs across local and container environments. |

---

## 5. Risk Register

| Risk | Likelihood | Impact | Mitigation |
| :--- | :--- | :--- | :--- |
| **Data Leakage (Pre-Match & Live)** | High | Critical | Strict chronological splits; point-in-time feature builder restricted to `match_date < target_date`; match-level grouping for live chase; automated leakage unit tests that delete future matches and assert identical features. |
| **Dataset Coverage & Schema Drift** | Medium | High | Inspect Cricsheet URLs, seasons (especially 2025/2026), and schema before training; document findings in `docs/DATASET.md`; adapt split years if 2026 is incomplete. |
| **Small-Sample Pre-Match Noise** | High | Medium | Only ~1,100 IPL matches exist; pre-match cricket outcomes have high variance. Compare honestly against Elo, home-team, and toss baselines; use walk-forward CV and probability calibration. |
| **8 GB RAM / Docker Desktop Exhaustion** | High | High | Cap WSL2 memory (~4 GB in `.wslconfig`), set Docker Compose `mem_limit` per service, cap MongoDB WiredTiger cache at 256 MB, use `float32` and `category` dtypes in Colab, and use CPU-only wheels in `backend/`. |
| **Franchise & Rule Changes** | Medium | Medium | Explicit team/venue JSON maps (keep Deccan Chargers separate from SRH); Impact Player era flag (2023+); exclude DLS from live model; exclude Super Over deliveries from live features. |
| **Missing Artifacts or DB Downtime** | Medium | Medium | Startup check returns `503 MODEL_UNAVAILABLE` if artifacts are missing (no fake outputs); predictions continue working if MongoDB is down. |
