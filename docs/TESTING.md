# Testing & Security Guide — IPL AI Win Predictor

---

## 1. Test Suites

### ML Preprocessing, Leakage & E2E Integration Tests (`tests/`)
Uses `backend/.venv` (which includes `pandas`, `pyarrow`, `scikit-learn`, `shap`, `mongomock`, `fastapi`, `pytest`):
```powershell
.\backend\.venv\Scripts\pytest.exe tests/ -v
```
Covers:
- Franchise & venue mapping rules (`Deccan Chargers` != `Sunrisers Hyderabad`)
- Deduplication, no-result exclusion, DLS/Super Over/Impact Player flags
- **Point-in-time leakage checks** (deleting future matches yields identical features; flipping match result leaves pre-match features unchanged; no match in multiple splits)
- Hand-calculated CRR, RRR, balls/wickets left, and pressure indicators
- End-to-end integration test (`test_e2e_integration.py`)

### Backend API & MongoDB Tests (`backend/tests/`)
```powershell
cd backend
.\.venv\Scripts\pytest.exe tests/ -v
```
Covers:
- `GET /api/v1/health` and Swagger `/docs`
- `503 MODEL_UNAVAILABLE` when artifacts are missing (no fabricated outputs)
- Valid predictions & SHAP explanations with tiny fixture models
- `422 VALIDATION_ERROR` for invalid teams, overs, wickets, and scores
- MongoDB persistence (`mongomock`), outcome updates, and graceful fallback when MongoDB is down

### Frontend Lint, Format & TypeScript Build (`frontend/`)
```powershell
cd frontend
npm run format:check
npm run lint
npm run build
```

---

## 2. Security Practices
- **No secrets in Git**: `.env` is git-ignored; only `.env.example` is committed.
- **Non-root API container**: `backend/Dockerfile` runs as `appuser`.
- **Read-only model volume**: `./ml/artifacts:/app/ml/artifacts:ro` in `docker-compose.yml`.
- **SHA-256 verification**: `ModelRegistry` verifies `checksums.sha256` and `feature_schema.json` version at startup.
- **Nginx headers**: `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: strict-origin-when-cross-origin`.
