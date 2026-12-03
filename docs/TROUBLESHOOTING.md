# Troubleshooting Guide — IPL AI Win Predictor

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| `503 MODEL_UNAVAILABLE` on `/api/v1/predict/*` | `ml/artifacts/` is missing or incomplete, or `checksums.sha256` / `feature_schema.json` failed verification. | Run Colab notebooks `01`–`06`, extract `ipl_artifacts.zip` into `ml/artifacts/`, run `scripts/verify_artifacts.py`, and restart backend. |
| `422 VALIDATION_ERROR` on live prediction | Invalid cricket input (`team1 == team2`, `overs` ending in `.6`–`.9`, `wickets > 10`, or `current_score >= target`). | Check input constraints: overs `.0`–`.5`, `current_score < target`, distinct canonical teams. |
| Prediction History shows "Unavailable" | MongoDB container is stopped or `MONGO_URI` is unreachable. | Predictions still work! Start MongoDB (`docker compose up -d mongo`) and refresh `/history`. |
| Windows 11 feels slow / freezes with Docker | WSL2 consuming too much of the 8 GB host RAM. | Verify `C:\Users\<You>\.wslconfig` sets `memory=4GB`, then run `wsl --shutdown` and restart Docker Desktop. |
| `ModuleNotFoundError: No module named 'ml'` in pytest | Running `pytest` without repo root on `PYTHONPATH`. | Run `pytest` from the repo root (`c:\Users\jadha\ipl`) where `pyproject.toml` sets `pythonpath = ["."]`. |
