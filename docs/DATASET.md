# Dataset Verification & Quality Report — IPL AI Win Predictor

All figures below were measured directly from `scripts/ingest.py` and `ml/datasets/processed/data_quality_report.json`.

---

## 1. Source & Coverage
- **Primary Source**: Cricsheet IPL JSON archive (`https://cricsheet.org/downloads/ipl_json.zip`, 5,214,168 bytes).
- **Secondary Source**: Kaggle IPL Complete Dataset (`patrickb1912`) — optional cross-check only (`kaggle_present: false` locally unless placed in `ml/datasets/raw/kaggle/`).
- **Date Range**: `2008-04-18` to `2026-05-31` (19 complete seasons: 2008–2026).

| Metric | Count |
| :--- | ---: |
| Raw Cricsheet matches | 1,243 |
| Duplicate `match_id`s removed | 0 |
| Duplicate `(date, teams, venue)` removed | 0 |
| No-result / abandoned matches excluded | 9 |
| **Clean matches (`matches.parquet`)** | **1,234** |
| Raw deliveries | 295,732 |
| Deliveries from excluded no-result matches | 828 |
| Super Over deliveries excluded from live features | 175 |
| **Clean deliveries (`deliveries.parquet`)** | **294,729** |
| DLS matches (retained & flagged `is_dls=True`) | 23 |
| Tied / Super Over matches (winner from `eliminator`) | 16 |
| Impact Player era matches (season >= 2023) | 288 |

---

## 2. Clean Matches Per Season

| Season | Matches | Season | Matches |
| :--- | ---: | :--- | ---: |
| 2008 | 58 | 2018 | 60 |
| 2009 | 57 | 2019 | 59 |
| 2010 | 60 | 2020 | 60 |
| 2011 | 72 | 2021 | 60 |
| 2012 | 74 | 2022 | 74 |
| 2013 | 76 | 2023 | 73 |
| 2014 | 60 | 2024 | 71 |
| 2015 | 57 | 2025 | 71 |
| 2016 | 60 | 2026 | 73 |
| 2017 | 59 | **Total** | **1,234** |

Because **2025 (71 matches)** and **2026 (73 matches)** are both complete in Cricsheet, the Master Prompt's chronological split holds cleanly:
- **Train**: 2008–2022 (946 matches)
- **Validation**: 2023–2024 (144 matches)
- **Test**: 2025–2026 (144 matches)

---

## 3. Standardisation & Mapping Results
- **Unmapped teams**: `0` (all raw names map cleanly via `ml/preprocessing/team_map.json` into 15 canonical franchises).
- **Unmapped venues**: `0` (all raw stadium names map cleanly via `ml/preprocessing/venue_map.json`).
- **Franchise integrity**: `Deccan Chargers` is kept separate from `Sunrisers Hyderabad`; `Gujarat Lions`, `Kochi Tuskers Kerala`, and `Pune Warriors India` remain separate franchises.
- **Missing values**: `city` is missing in 51 matches (e.g., UAE venues where `city` was omitted in Cricsheet metadata); all core prediction fields (`match_date`, `team1`, `team2`, `venue`, `toss_winner`, `toss_decision`, `winner`) have `0` missing values.

---

## 4. Incremental Updates (Adding a New Season)
To add a future season without rebuilding the app:
1. Drop new Cricsheet `.json` match files into `ml/datasets/raw/cricsheet_extra/` (or re-run `python scripts/ingest.py --force-download`).
2. Run `python scripts/ingest.py --skip-download` (or without `--skip-download` to refresh from Cricsheet).
3. Re-run the Colab training notebooks (`01` through `06`) and export updated artifacts to `ml/artifacts/`.
