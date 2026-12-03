# Deployment Guide (Free-Tier Options & Checks)

This guide summarises free-tier hosting options verified against current provider limits. **Always verify current pricing/quotas on each provider's dashboard before deploying.**

---

## 1. Recommended Free-Tier Stack

| Layer | Option | Current Free-Tier Limits | Notes & Risks |
| :--- | :--- | :--- | :--- |
| **Frontend (Static SPA)** | **Cloudflare Pages** | Unlimited static bandwidth, 500 builds/month, 25 MiB max file size, 20,000 files/site. | Set `VITE_API_BASE_URL` or configure proxy/CORS to point to your backend URL. |
| **Backend API (Container)** | **Render (Free Web Service)** | **512 MB RAM**, <1 vCPU, 750 free hours/month, **spins down after 15 min inactivity** (~1 min cold start), ephemeral filesystem, 5 GB/month bandwidth. | **Important**: `512 MB RAM` is tight if loading large SHAP/tree models + Pandas. Test memory usage locally (`docker stats`) with your exported `ml/artifacts/` before deploying. |
| **Database** | **MongoDB Atlas (M0 Free Tier)** | **512 MB** hard storage limit (documents + indexes combined). | Enough for tens of thousands of prediction history documents. |

---

## 2. What You Must Check Yourself Before Deploying
1. **Model artifact size & RAM**: Check the combined RAM of `backend` with your Colab `ml/artifacts/` loaded. If it exceeds ~450 MB, a 512 MB free container on Render may OOM (`137`). Keep `live_chase` tree depth/estimators compact or upgrade the API instance.
2. **CORS**: In `backend/app/main.py`, add your deployed Cloudflare Pages URL (e.g. `https://your-app.pages.dev`) to `allow_origins`.
3. **Environment variables**: Set `MONGO_URI` (Atlas SRV connection string), `MONGO_DB_NAME`, `MODEL_ARTIFACTS_DIR`, and `APP_ENV=production` in the host's secret settings — never commit them.
4. **Atlas IP Allowlist**: Configure MongoDB Atlas Network Access for your backend host.
