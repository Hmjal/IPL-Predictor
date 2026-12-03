"""CLI script to ingest, clean, and export IPL datasets to Parquet."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

# Allow running directly as `python scripts/ingest.py` from repo root
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ml.preprocessing.cleaner import clean_dataset  # noqa: E402
from ml.preprocessing.loader import (  # noqa: E402
    download_cricsheet_zip,
    extract_cricsheet_zip,
    load_cricsheet_directory,
    load_kaggle_crosscheck,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("ingest")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest and clean Cricsheet IPL data.")
    parser.add_argument(
        "--force-download",
        action="store_true",
        help="Re-download ipl_json.zip from Cricsheet even if cached.",
    )
    parser.add_argument(
        "--skip-download",
        action="store_true",
        help="Use existing local files in ml/datasets/raw/ without network calls.",
    )
    args = parser.parse_args()

    raw_dir = REPO_ROOT / "ml" / "datasets" / "raw"
    cric_zip_dir = raw_dir / "cricsheet"
    cric_json_dir = cric_zip_dir / "json"
    cric_extra_dir = raw_dir / "cricsheet_extra"
    kaggle_dir = raw_dir / "kaggle"
    processed_dir = REPO_ROOT / "ml" / "datasets" / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)

    if not args.skip_download:
        zip_path = download_cricsheet_zip(cric_zip_dir, force=args.force_download)
        extract_cricsheet_zip(zip_path, cric_json_dir)

    matches_df, deliveries_df = load_cricsheet_directory([cric_json_dir, cric_extra_dir])
    if matches_df.empty:
        raise RuntimeError(f"No Cricsheet JSON match files found in {cric_json_dir}")

    kaggle_df = load_kaggle_crosscheck(kaggle_dir)
    m_clean, d_clean, report = clean_dataset(matches_df, deliveries_df, kaggle_df=kaggle_df)

    matches_out = processed_dir / "matches.parquet"
    deliveries_out = processed_dir / "deliveries.parquet"
    report_out = processed_dir / "data_quality_report.json"

    m_clean.to_parquet(matches_out, index=False)
    d_clean.to_parquet(deliveries_out, index=False)
    report_out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    logger.info("Saved clean matches (%d rows) -> %s", len(m_clean), matches_out)
    logger.info("Saved clean deliveries (%d rows) -> %s", len(d_clean), deliveries_out)
    logger.info("Saved quality report -> %s", report_out)


if __name__ == "__main__":
    main()
