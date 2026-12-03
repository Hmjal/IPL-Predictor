# IPL AI Win Predictor

An end-to-end machine learning web application for predicting Indian Premier League (IPL) match win probabilities (**Pre-Match**, **Post-Toss**, and **Live Second-Innings Chase**) with **SHAP feature-family explainability**, historical analytics, what-if match simulation, and MongoDB prediction history.

---

## Architecture
- **Offline ML Training (Google Colab)**: Cricsheet IPL JSON (`2008–2026`, `1,234` clean matches) → Point-in-Time Features → Walk-Forward Validation, Optuna Tuning & Probability Calibration → Exported `ml/artifacts/` with SHA-256 checksums.
- **Serving Stack (Docker Compose)**: Nginx + React 18 TypeScript SPA (`:8080`) → FastAPI Inference API (`:8000`, non-root, CPU-only) → MongoDB 7 (`256 MB` cache cap, prediction history only).

---

## Quick Start (Local Development)

### 1. Backend API
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-api.txt
uvicorn app.main:app --reload --port 8000
```
- Health check: `http://127.0.0.1:8000/api/v1/health`
- Swagger UI: `http://127.0.0.1:8000/docs`

### 2. Frontend SPA
```powershell
cd frontend
npm install
npm run dev
```
- Open `http://localhost:5173`

### 3. Docker Compose (Full Stack)
```powershell
docker compose up --build
```
- Web App: `http://localhost:8080`
- API Docs: `http://localhost:8000/docs`

### 4. Train Models in Google Colab
Follow [COLAB_GUIDE.md](docs/COLAB_GUIDE.md) to run `ml/notebooks/01_data_and_eda.ipynb` through `06_export.ipynb`, extract `ipl_artifacts.zip` into `ml/artifacts/`, and verify with:
```powershell
python scripts/verify_artifacts.py
```

---

## Screenshots
*(Add screenshots after extracting your Colab `ml/artifacts/` and running the app locally)*
- `docs/screenshots/pre_match.png` — Pre-Match & Post-Toss Prediction with SHAP Explainability
- `docs/screenshots/live_chase.png` — Live Second-Innings Chase Scoreboard & Probability Bar
- `docs/screenshots/model_performance.png` — Calibration Curve & Baseline Comparison

---

## Documentation
- [Master Prompt & Rules](docs/MASTER_PROMPT.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Feature Scope (Tiers 1–3)](docs/SCOPE.md)
- [Prerequisites (Windows 11)](docs/PREREQUISITES.md)
- [Dataset Verification Report](docs/DATASET.md) & [Data Dictionary](docs/DATA_DICTIONARY.md)
- [Feature Engineering Guide](docs/FEATURES.md)
- [Google Colab Training Guide](docs/COLAB_GUIDE.md) & [Model Integration Guide](docs/MODEL_INTEGRATION.md)
- [API Reference](docs/API.md)
- [Docker Guide](docs/DOCKER_GUIDE.md)
- [Testing & Security Guide](docs/TESTING.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Troubleshooting Guide](docs/TROUBLESHOOTING.md)
- [Model Card](docs/MODEL_CARD.md)
- [Interview & Resume Guide](docs/INTERVIEW_GUIDE.md)
