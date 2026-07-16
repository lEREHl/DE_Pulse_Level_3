# scrapers/adzuna_scraper.py
# Fetches DE job listings from the Adzuna Jobs API.
#
# DE principle: APIs > scraping whenever possible.
# APIs give you structured JSON directly — no HTML parsing, no bot detection,
# no fragile CSS selectors. The data contract is stable.
# Adzuna's free tier: 50k calls/month. More than enough for this project.

import time
import logging
import requests
from datetime import datetime, timezone

from config import (
    ADZUNA_APP_ID,
    ADZUNA_APP_KEY,
    ADZUNA_BASE_URL,
    ADZUNA_COUNTRY,
    SEARCH_KEYWORD,
    RESULTS_PER_PAGE,
    MAX_PAGES,
    REQUEST_DELAY,
    REQUEST_TIMEOUT,
)

logger = logging.getLogger(__name__)


def build_request_params(page: int) -> dict:
    """
    Build the query parameters for one API request.
    Adzuna uses standard query params for auth + search config.
    """
    return {
        "app_id":         ADZUNA_APP_ID,
        "app_key":        ADZUNA_APP_KEY,
        "results_per_page": RESULTS_PER_PAGE,
        "what":           SEARCH_KEYWORD,   # Job title / keyword search
        "content-type":   "application/json",
        "sort_by":        "date",           # Most recent first
    }


def fetch_page(session: requests.Session, page: int) -> dict | None:
    """
    Fetch one page of results from Adzuna. Returns parsed JSON or None.
    """
    url = f"{ADZUNA_BASE_URL}/{ADZUNA_COUNTRY}/search/{page}"
    params = build_request_params(page)

    try:
        logger.info(f"Fetching page {page}: {url}")
        response = session.get(url, params=params, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        return response.json()

    except requests.exceptions.HTTPError as e:
        logger.error(f"HTTP {e.response.status_code} on page {page}: {e.response.text[:200]}")
    except requests.exceptions.RequestException as e:
        logger.error(f"Request failed on page {page}: {e}")

    return None


def parse_job(raw: dict, scraped_at: str, page: int) -> dict:
    """
    Normalize a single raw Adzuna job object into our standard schema.

    Why normalize? The raw API response has deeply nested fields and
    Adzuna-specific key names. We flatten it to a consistent schema now
    so every downstream layer (Postgres, dbt, dashboard) speaks the same language.
    This is the earliest form of a "staging transform" — a concept central to dbt.
    """
    return {
        # Core fields
        "title":       raw.get("title", "").strip(),
        "company":     raw.get("company", {}).get("display_name", "Unknown"),
        "location":    raw.get("location", {}).get("display_name", "Unknown"),
        "description": raw.get("description", "").strip(),

        # Compensation & type
        "salary_min":  raw.get("salary_min"),
        "salary_max":  raw.get("salary_max"),
        "contract_type": raw.get("contract_type", ""),     # full_time / contract / etc.
        "contract_time": raw.get("contract_time", ""),     # permanent / temporary

        # URLs & IDs
        "job_url":     raw.get("redirect_url", ""),
        "source_id":   raw.get("id", ""),                  # Adzuna's internal job ID

        # Dates
        "created":     raw.get("created", ""),             # When job was posted
        "scraped_at":  scraped_at,

        # Provenance — critical for deduplication at Level 2
        "source":      "adzuna",
        "page_number": page,
    }


def scrape_jobs(max_pages: int = MAX_PAGES) -> list[dict]:
    """
    Main entry point. Paginates through Adzuna and returns
    all collected jobs as a list of normalized dicts.
    """
    # Validate credentials before making any requests
    if "YOUR_APP_ID" in ADZUNA_APP_ID or "YOUR_APP_KEY" in ADZUNA_APP_KEY:
        logger.error(
            "Adzuna credentials not set. "
            "Get your free key at https://developer.adzuna.com/ "
            "then update config.py or set ADZUNA_APP_ID / ADZUNA_APP_KEY env vars."
        )
        return []

    all_jobs = []
    scraped_at = datetime.now(timezone.utc).isoformat()

    with requests.Session() as session:
        for page in range(1, max_pages + 1):
            data = fetch_page(session, page)

            if not data:
                logger.warning(f"Empty response on page {page}, stopping.")
                break

            raw_jobs = data.get("results", [])

            if not raw_jobs:
                logger.info(f"No more results at page {page}.")
                break

            # Log total count from API on first page
            if page == 1:
                total = data.get("count", "unknown")
                logger.info(f"Adzuna reports ~{total} total results for '{SEARCH_KEYWORD}'")

            page_jobs = [parse_job(j, scraped_at, page) for j in raw_jobs]
            all_jobs.extend(page_jobs)
            logger.info(f"Page {page}: {len(page_jobs)} jobs (total: {len(all_jobs)})")

            if page < max_pages:
                time.sleep(REQUEST_DELAY)

    logger.info(f"Scrape complete. {len(all_jobs)} jobs collected.")
    return all_jobs
