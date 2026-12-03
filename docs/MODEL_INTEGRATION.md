# Model Integration Guide — IPL AI Win Predictor

This guide explains how to move trained artifacts from Google Colab into the local application safely.

---

## 1. Where to Put Downloaded Artifacts
1. Extract `ipl_artifacts.zip` (downloaded from `06_export.ipynb`) directly into:
   ```text
   c:\Users\jadha\ipl\ml\artifacts\
   ```
   **Never** copy model binaries into `backend/app/`. The backend reads `ml/artifacts/` as a read-only volume.
2. Expected directory layout inside `ml/artifacts/`:
   ```text
   ml/artifacts/
   ├── feature_schema.json
   ├── checksums.sha256
   ├── pre_match/
   │   ├── model.joblib
   │   ├── explain_pipeline.joblib
   │   ├── metrics.json
   │   └── metadata.json
   ├── post_toss/ (...)
   ├── live_chase/ (...)
   └── analytics/
       ├── teams.json
       ├── head_to_head.json
       ├── venues.json
       ├── players.json
       └── historical_matches.parquet
   ```

---

## 2. Verify Artifacts Locally
Run the verification script from the repo root:
```powershell
.\ml\.venv\Scripts\python.exe scripts/verify_artifacts.py
```
This checks that every required file exists, all SHA-256 checksums in `checksums.sha256` match, and `feature_schema.json` matches version `1.0.0`.

---

## 3. Restart & Confirm in API
1. Restart the backend (or run `docker compose up --build` in Phase 10).
2. Confirm `GET /api/v1/models` returns the loaded model version, training date, and `200 OK`.
3. Note: `.gitignore` ignores large `.joblib` and `.parquet` files while allowing `metrics.json`, `metadata.json`, `feature_schema.json`, and `checksums.sha256` to be committed if desired.
