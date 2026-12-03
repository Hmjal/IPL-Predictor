# API Reference — IPL AI Win Predictor (`/api/v1`)

Interactive Swagger/OpenAPI docs are served at `GET /docs` (and OpenAPI JSON at `GET /openapi.json`).

Every response includes an `X-Request-ID` header. Errors follow a consistent structure:
```json
{
  "error": {
    "code": "MODEL_UNAVAILABLE",
    "message": "Model 'pre_match' is unavailable. Artifact missing or not loaded",
    "details": {}
  }
}
```

---

## Endpoints

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Service status, loaded models, and missing models. |
| `POST` | `/api/v1/predict/pre-match` | Pre-match win probability + SHAP family attributions. Returns `503 MODEL_UNAVAILABLE` if artifact missing. |
| `POST` | `/api/v1/predict/post-toss` | Post-toss win probability (`toss_winner`, `toss_decision`). |
| `POST` | `/api/v1/predict/live` | Live 2nd-innings chase win probability (`target`, `current_score < target`, valid `overs` `.0`–`.5`, `wickets_lost` `0–10`). |
| `GET` | `/api/v1/teams` | Canonical IPL franchises and precomputed stats/Elo. |
| `GET` | `/api/v1/teams/head-to-head` | Head-to-head record (`?team_a=...&team_b=...`). |
| `GET` | `/api/v1/venues` | Precomputed stadium statistics. |
| `GET` | `/api/v1/players` | Precomputed player batting/bowling stats (`?search=...&limit=50`). |
| `GET` | `/api/v1/matches` | Paginated historical matches (`?season=2024&team=...&limit=50&offset=0`). |
| `GET` | `/api/v1/models` | Loaded model metadata, schema version, and SHA-256 verification status. |
| `GET` | `/api/v1/models/performance` | Real `metrics.json` evaluation results & baselines. |
| `GET` | `/api/v1/history` | MongoDB prediction history + accuracy from recorded results (gracefully returns `available: false` if DB is down). |
| `PATCH` | `/api/v1/history/{prediction_id}/result` | Record `actual_winner` for an existing prediction. |
