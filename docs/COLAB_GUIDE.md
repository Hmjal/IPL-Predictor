# Google Colab Training Guide — IPL AI Win Predictor

All ML training runs **exclusively in Google Colab** (free CPU/GPU runtime). Never run training locally on your 8 GB laptop or inside Docker.

---

## Step-by-Step: Running Training Tomorrow
1. **Push your repo to GitHub** (`git push origin master`).
   - If your repository is **private**, create a GitHub Personal Access Token (read-only `repo` scope) and save it in Colab's left sidebar (**Secrets** key icon) as `GITHUB_TOKEN`.
2. Open [colab.research.google.com](https://colab.research.google.com/) and upload or open each notebook from `ml/notebooks/` in order:
   1. `01_data_and_eda.ipynb` (~1–2 min)
   2. `02_features.ipynb` (~2 min)
   3. `03_pre_match_training.ipynb` (~3–5 min)
   4. `04_live_training.ipynb` (~5–8 min)
   5. `05_explainability.ipynb` (~2 min)
   6. `06_export.ipynb` (~1–2 min)
3. In the first code cell of each notebook, replace `REPO_URL` with your actual GitHub repository URL.
4. Click **Runtime -> Run all** for each notebook in sequence.
5. At the end of `06_export.ipynb`, Colab will automatically download `ipl_artifacts.zip` (and also keep a backup in your Google Drive under `MyDrive/ipl_predictor/artifacts/`).

---

## Retraining When a New IPL Season Is Added
1. Drop new Cricsheet `.json` match files into `ml/datasets/raw/cricsheet_extra/` (or let `scripts/ingest.py` download the latest `ipl_json.zip` from Cricsheet).
2. Re-run notebooks `01` through `06` in Colab.
3. Extract the new `ipl_artifacts.zip` into `ml/artifacts/` and verify with `scripts/verify_artifacts.py`.
