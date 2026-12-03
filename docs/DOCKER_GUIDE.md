# Docker Guide — IPL AI Win Predictor

This project uses Docker Compose with strict memory limits tuned for an **8 GB RAM Windows 11 laptop** (total container cap ~2.1 GB inside a 4 GB `.wslconfig` WSL2 budget).

---

## 1. Prerequisites
Ensure Docker Desktop (with WSL2 backend) is running and `C:\Users\<YourUsername>\.wslconfig` caps WSL2 at 4 GB (see [PREREQUISITES.md](file:///c:/Users/jadha/ipl/docs/PREREQUISITES.md)).

---

## 2. Common Commands

| Action | Command |
| :--- | :--- |
| **Build & Start** | `docker compose up --build` |
| **Start in Background** | `docker compose up -d --build` |
| **Stop (keep DB data)** | `docker compose down` |
| **Stop & Wipe DB Volume** | `docker compose down -v` |
| **Rebuild Single Service** | `docker compose build --no-cache backend` |
| **View All Logs** | `docker compose logs -f` |
| **View Backend Logs** | `docker compose logs -f backend` |
| **Check Container Status** | `docker compose ps` |
| **Check RAM / CPU Usage** | `docker stats --no-stream` |

---

## 3. Service URLs (When Running)
- **Web App (Nginx + React)**: `http://localhost:8080`
- **Backend API Docs (Swagger)**: `http://localhost:8000/docs`
- **Backend Health Check**: `http://localhost:8000/api/v1/health`

---

## 4. Debugging Tips
- **`503 MODEL_UNAVAILABLE` on predictions**: Confirm `ml/artifacts/` contains the extracted Colab bundle (`pre_match/`, `post_toss/`, `live_chase/`, `feature_schema.json`, `checksums.sha256`, `analytics/`). Because `./ml/artifacts` is mounted read-only (`:ro`), simply extract the files on Windows and run `docker compose restart backend`.
- **MongoDB down**: Predictions still succeed; `GET /api/v1/history` reports unavailable gracefully.
- **High RAM on Windows**: Run `wsl --shutdown` in PowerShell after stopping containers to reclaim WSL2 memory.
