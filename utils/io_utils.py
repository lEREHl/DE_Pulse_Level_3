# utils/io_utils.py
# Handles all file I/O. Main job: take a list of job dicts and persist them.
#
# DE principle: Raw data is sacred. Always save exactly what you scraped
# before any transformation. At Level 2, Postgres becomes the store,
# but you'll keep these raw files as your "data lake" backup layer.

import json
import csv
import os
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def generate_filename(prefix: str, extension: str, output_dir: str) -> str:
    """
    Generate a timestamped filename.
    Example: raw_data/adzuna_jobs_2024-11-14_09-32-15.json

    Timestamped filenames are a DE standard — you can tell exactly when
    a batch was collected without opening the file. Also prevents overwriting
    previous runs, giving you a natural history of snapshots.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"{prefix}_{timestamp}.{extension}"
    return os.path.join(output_dir, filename)


def ensure_output_dir(path: str) -> None:
    """Create the output directory if it doesn't exist."""
    os.makedirs(path, exist_ok=True)


def save_as_json(jobs: list[dict], output_dir: str) -> str:
    """
    Save jobs as a pretty-printed JSON file.
    Returns the path of the saved file.

    JSON is the preferred raw format because:
    - Handles nested fields (like our 'tags' list) without flattening
    - Self-describing: field names travel with the data
    - Easy to inspect manually in any editor
    """
    ensure_output_dir(output_dir)
    filepath = generate_filename("adzuna_jobs", "json", output_dir)

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(
            {
                "metadata": {
                    "total_records": len(jobs),
                    "generated_at": datetime.now().isoformat(),
                    "source": "adzuna.com",
                },
                "jobs": jobs,
            },
            f,
            indent=2,
            ensure_ascii=False,  # Preserves non-ASCII chars in company names etc.
        )

    logger.info(f"Saved {len(jobs)} jobs to {filepath}")
    return filepath


def save_as_csv(jobs: list[dict], output_dir: str) -> str:
    """
    Save jobs as a CSV file.
    Returns the path of the saved file.

    CSV is useful for quick Excel/Sheets inspection but loses nested structure —
    the 'tags' list gets flattened to a pipe-separated string.
    Good for sharing with non-technical stakeholders. Less good for pipelines.
    """
    if not jobs:
        logger.warning("No jobs to save as CSV")
        return ""

    ensure_output_dir(output_dir)
    filepath = generate_filename("adzuna_jobs", "csv", output_dir)

    # Flatten list fields for CSV compatibility
    flattened = []
    for job in jobs:
        flat = job.copy()
        if isinstance(flat.get("tags"), list):
            flat["tags"] = " | ".join(flat["tags"])
        flattened.append(flat)

    fieldnames = list(flattened[0].keys())

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(flattened)

    logger.info(f"Saved {len(jobs)} jobs to {filepath}")
    return filepath


def save_jobs(jobs: list[dict], output_dir: str, format: str = "json") -> str:
    """
    Public interface for saving. Routes to the appropriate format handler.
    main.py calls this — it doesn't need to know about JSON vs CSV internals.
    """
    if not jobs:
        logger.warning("No jobs to save.")
        return ""

    if format == "csv":
        return save_as_csv(jobs, output_dir)
    else:
        return save_as_json(jobs, output_dir)
