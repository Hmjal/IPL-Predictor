# Dataset Verification Plan

Before writing feature engineering or training code, we will inspect and verify the actual data sources in Phase 3 and record all real findings in `docs/DATASET.md`. **No assumptions about season coverage or schema will be made.**

---

## 1. Sources to Inspect
1. **Primary Source — Cricsheet IPL Data** (`https://cricsheet.org/downloads/`)
   - Verify the exact download URL and format (e.g., `ipl_json.zip` or `ipl_csv2.zip` — ball-by-ball + match info).
   - If the sandbox lacks network access, provide exact manual download instructions and target path (`ml/datasets/raw/`).
2. **Secondary Source — Kaggle IPL Complete Dataset (`patrickb1912`)**
   - Used **only** to cross-check older seasons (expected 2008–2020).
   - Never merge by row concatenation; match games by `(match_date, team1, team2, venue)` and keep one canonical `match_id` with `data_source` recorded.

---

## 2. Verification Checks
For every raw dataset loaded, the Phase 3 ingestion script will compute and log:
1. **Coverage**: Min/max match dates, list of seasons, and exact match count per season (checking whether 2025/2026 are complete, partial, or absent).
2. **Schema & Types**: Column names, data types, and missing-value counts per column.
3. **Duplicates**: Duplicate `match_id`s and duplicate `(date, teams, venue)` records across Cricsheet and Kaggle.
4. **Special Match Outcomes**:
   - Count of **no-result / abandoned** matches (to be excluded from training).
   - Count of **DLS-decided** matches (excluded from live chase training due to revised targets; retained in historical stats with `is_dls = True`).
   - Count of **Tied / Super Over** matches (labelled by final Super Over winner; Super Over deliveries excluded from live chase features).
5. **Unmapped Entities**:
   - List all raw team names and verify 100% map cleanly via `ml/preprocessing/team_map.json` (keeping `Deccan Chargers` separate from `Sunrisers Hyderabad`, `Gujarat Lions`, `Kochi Tuskers Kerala`, and `Pune Warriors India` as separate franchises).
   - List all raw venue and city names and verify 100% map cleanly via `ml/preprocessing/venue_map.json`.

---

## 3. Split Adaptation Rule
- Target chronological split: **Train 2008–2022**, **Validation 2023–2024**, **Test 2025–2026**.
- If inspection reveals 2026 is absent or has too few matches, we will document the exact observed range in `docs/DATASET.md` and adapt the validation/test boundary transparently (e.g., testing on 2025 or the latest complete season) without ever leaking future matches into training.
