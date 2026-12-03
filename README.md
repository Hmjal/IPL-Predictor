# IPL AI Win Predictor

An end-to-end machine learning web application that predicts Indian Premier League (IPL) match win probabilities (pre-match, post-toss, and live second-innings chase) with SHAP explainability, historical analytics, match simulation, and prediction history.

> **Project Status**: Phase 2 (Project Initialisation). See [docs/MASTER_PROMPT.md](docs/MASTER_PROMPT.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Architecture Overview
- **Offline ML Training (Google Colab)**: Cricsheet (+ Kaggle cross-check) -> Point-in-Time Features -> Walk-Forward Tuning & Calibration -> Exported Artifacts (`ml/artifacts/`).
- **Serving (Docker Compose)**: Nginx + React 18 TypeScript SPA -> FastAPI Inference API -> MongoDB 7 (Prediction History).

## Quick Start (Local Development)

### Backend
```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-api.txt
uvicorn app.main:app --reload --port 8000
```
Health check: `http://localhost:8000/api/v1/health`

### Frontend
```powershell
cd frontend
npm install
npm run dev
```

## Documentation
- [Master Prompt & Rules](docs/MASTER_PROMPT.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Feature Scope](docs/SCOPE.md)
- [Prerequisites (Windows 11)](docs/PREREQUISITES.md)
- [Dataset Verification Plan](docs/DATASET_PLAN.md)
- [Folder Guide](docs/FOLDER_GUIDE.md)
