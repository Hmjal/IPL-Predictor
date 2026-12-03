# Folder Guide — IPL AI Win Predictor

This document explains the purpose of every major folder and file in the repository.

| Path | Purpose |
| :--- | :--- |
| `frontend/` | React 18 + TypeScript + Vite web application (Nginx in Docker). |
| `frontend/src/pages/` | Top-level route components (one file per page). |
| `frontend/src/components/` | Reusable UI components (cards, charts, probability bars, SHAP panel). |
| `frontend/src/api/` | Typed HTTP client functions calling `/api/v1/*`. |
| `frontend/src/hooks/` | Custom React hooks (theme, API query hooks). |
| `frontend/src/types/` | Shared TypeScript interfaces matching backend Pydantic schemas. |
| `frontend/src/theme/` | Dark/light theme tokens and Tailwind styling helpers. |
| `backend/` | Python FastAPI inference service (CPU-only, never trains). |
| `backend/app/main.py` | FastAPI application entry point, middleware, and router registration. |
| `backend/app/api/v1/` | Versioned API route handlers (`health`, `predict`, `teams`, `players`, `history`, `model`). |
| `backend/app/core/` | Centralised config (`config.py`), structured logging, and error handlers. |
| `backend/app/schemas/` | Pydantic v2 request/response validation schemas. |
| `backend/app/services/` | Business logic for prediction, SHAP explainability, analytics, and history. |
| `backend/app/ml/` | Model loader, SHA-256 checksum verifier, and inference feature builder. |
| `backend/app/db/` | MongoDB 7 connection and prediction history repositories. |
| `backend/tests/` | FastAPI unit and API integration tests (`pytest`). |
| `backend/requirements-api.txt` | Pinned CPU-only inference dependencies for Docker & API. |
| `ml/` | Offline ML pipeline and Google Colab notebooks (never run in Docker). |
| `ml/datasets/raw/` | Raw Cricsheet and Kaggle files (git-ignored). |
| `ml/datasets/processed/` | Cleaned Parquet tables (git-ignored). |
| `ml/preprocessing/` | Data ingestion, cleaning, and editable team/venue mapping files. |
| `ml/feature_engineering/` | Point-in-time pre-match and live chase feature builders + leakage tests. |
| `ml/training/` | Model training, Optuna tuning, and probability calibration scripts. |
| `ml/evaluation/` | Metrics, calibration curves, and baseline comparisons. |
| `ml/notebooks/` | Reproducible Google Colab notebooks (`01_data_and_eda` to `06_export`). |
| `ml/artifacts/` | Exported models (binaries git-ignored), `metrics.json`, `metadata.json`, `feature_schema.json`, SHA-256 checksums, and precomputed analytics. |
| `tests/` | Cross-service and end-to-end tests. |
| `docs/` | Project documentation (architecture, scope, dataset, features, guides, model card). |
| `scripts/` | CLI helpers (`ingest.py`, `verify_artifacts.py`, health checks). |
| `.github/workflows/` | GitHub Actions CI pipelines (lint, tests, Docker build; never training). |
| `pyproject.toml` | Shared Python formatting (`black`) and linting (`ruff`) configuration. |
| `.env.example` | Template of required environment variables (no secrets committed). |
