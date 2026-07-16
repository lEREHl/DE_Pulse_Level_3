import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import logging
from config import RAW_DATA_DIR, OUTPUT_FORMAT, MAX_PAGES
from scrapers.adzuna_scraper import scrape_jobs
from utils.io_utils import save_jobs
from db.loader import load_jobs, get_job_count


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def run_pipeline():
    logger = logging.getLogger(__name__)
    logger.info("=" * 55)
    logger.info("DE Pulse — Level 2 Pipeline Starting")
    logger.info("=" * 55)

    # ------------------------------------------------------------------
    # STEP 1: Extract — identical to Level 1
    # ------------------------------------------------------------------
    logger.info("STEP 1: Scraping jobs from Adzuna...")
    jobs = scrape_jobs(max_pages=MAX_PAGES)

    if not jobs:
        logger.error("No jobs collected. Exiting.")
        sys.exit(1)

    logger.info(f"Scraped {len(jobs)} jobs.")

    # ------------------------------------------------------------------
    # STEP 2: Save raw JSON — same as Level 1
    # We keep this even though Postgres is now primary storage.
    # Raw files = your backup + audit trail. Never throw away raw data.
    # ------------------------------------------------------------------
    logger.info("STEP 2: Saving raw backup to disk...")
    save_jobs(jobs, RAW_DATA_DIR, format=OUTPUT_FORMAT)

    # ------------------------------------------------------------------
    # STEP 3: Load into Postgres — new in Level 2
    # ------------------------------------------------------------------
    logger.info("STEP 3: Loading jobs into PostgreSQL...")
    result = load_jobs(jobs)

    logger.info("=" * 55)
    logger.info(f"Pipeline complete.")
    logger.info(f"  This run  → inserted: {result['inserted']}, skipped: {result['skipped']}, errors: {result['errors']}")

    total = get_job_count()
    if total >= 0:
        logger.info(f"  Total jobs in DB → {total}")
    logger.info("=" * 55)


if __name__ == "__main__":
    setup_logging()
    run_pipeline()
