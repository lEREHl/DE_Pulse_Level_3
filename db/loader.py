# db/loader.py
# This module owns everything database-related:
# connecting, inserting, and deduplicating.
#
# DE principle: one module = one responsibility.
# main.py doesn't know SQL exists. It just calls load_jobs().

import logging
import psycopg2
from psycopg2.extras import execute_values
from config import DB_CONFIG

logger = logging.getLogger(__name__)


def get_connection():
    """
    Create and return a Postgres connection using credentials from config.
    psycopg2.connect() is the Python equivalent of clicking
    "Connect" in DBeaver — it opens the channel to the database.
    """
    return psycopg2.connect(**DB_CONFIG)


def load_jobs(jobs: list[dict]) -> dict:
    """
    Insert jobs into raw_jobs table. Skips duplicates automatically.

    Returns a summary dict so main.py can log what happened:
    {"inserted": 142, "skipped": 8, "errors": 0}

    This is the core of Level 2. The deduplication strategy is:
    ON CONFLICT (source_id) DO NOTHING
    — if a job's source_id already exists, Postgres silently skips it.
    No crash, no duplicate, no extra code needed.
    """
    if not jobs:
        logger.warning("load_jobs called with empty list, nothing to do.")
        return {"inserted": 0, "skipped": 0, "errors": 0}

    inserted = 0
    skipped  = 0
    errors   = 0

    # Each job dict becomes one row. We extract values in a fixed order
    # that matches the INSERT column list below.
    def job_to_row(job: dict) -> tuple:
        source_id = job.get("source_id")

        if not source_id:
            return None 
        return (
            job.get("source_id"),
            job.get("title"),
            job.get("company"),
            job.get("location"),
            job.get("description"),
            job.get("salary_min"),
            job.get("salary_max"),
            job.get("contract_type"),
            job.get("contract_time"),
            job.get("job_url"),
            job.get("created"),
            job.get("scraped_at"),
            job.get("source", "adzuna"),
        )

    rows = [job_to_row(j) for j in jobs if job_to_row(j) is not None]

    # The SQL for inserting one batch of rows.
    # %s is a placeholder — psycopg2 fills in the actual values safely.
    # This prevents SQL injection: user data never touches the query string directly.
    #
    # ON CONFLICT (source_id) DO NOTHING is the deduplication magic.
    # If source_id already exists → skip this row silently.
    # If source_id is new → insert it.
    INSERT_SQL = """
        INSERT INTO raw_jobs (
            source_id, title, company, location, description,
            salary_min, salary_max, contract_type, contract_time,
            job_url, created, scraped_at, source
        )
        VALUES %s
        ON CONFLICT (source_id) DO NOTHING
    """

    try:
        conn = get_connection()
        cursor = conn.cursor()

        # execute_values is psycopg2's fast bulk insert.
        # Much faster than calling cursor.execute() in a loop.
        # It batches all rows into one SQL statement.
        execute_values(cursor, INSERT_SQL, rows)

        # rowcount tells us how many rows were actually inserted.
        # Skipped (conflicted) rows don't count.
        inserted = cursor.rowcount
        skipped  = len(rows) - inserted

        # COMMIT makes the inserts permanent.
        # Without this line, the rows exist temporarily in the transaction
        # but disappear when the connection closes.
        conn.commit()

        cursor.close()
        conn.close()

        logger.info(f"DB load complete — inserted: {inserted}, skipped (duplicates): {skipped}")

    except psycopg2.Error as e:
        errors = len(rows)
        logger.error(f"Database error during load: {e}")
        # If we have a connection, roll back any partial changes
        try:
            conn.rollback()
            conn.close()
        except Exception:
            pass

    return {"inserted": inserted, "skipped": skipped, "errors": errors}


def get_job_count() -> int:
    """
    Returns total number of jobs currently in the table.
    Useful for sanity checks after each run.
    """
    try:
        conn   = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM raw_jobs")
        count = cursor.fetchone()[0]
        cursor.close()
        conn.close()
        return count
    except psycopg2.Error as e:
        logger.error(f"Could not get job count: {e}")
        return -1
