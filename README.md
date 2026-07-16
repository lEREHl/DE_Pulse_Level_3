# DE Pulse — Level 3

**DE Pulse** is a data engineering learning project that builds an end-to-end pipeline for collecting, storing, and analyzing **Data Engineer job postings** from the [Adzuna Jobs API](https://developer.adzuna.com/). The pipeline extracts raw job data, persists it in PostgreSQL, and transforms it with **dbt** to produce analytics-ready datasets — including skill demand analysis from job descriptions.

This repository represents **Level 3** of the DE Pulse curriculum: it extends the Level 2 ingestion pipeline (extract → raw backup → PostgreSQL load) with a **dbt transformation layer** for staging and mart models.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Setup](#setup)
- [Configuration](#configuration)
- [Running the Pipeline](#running-the-pipeline)
- [Database Schema](#database-schema)
- [dbt Transformations](#dbt-transformations)
- [Data Flow Example](#data-flow-example)
- [Design Principles](#design-principles)
- [Troubleshooting](#troubleshooting)

---

## Overview

DE Pulse answers a practical question for aspiring and practicing data engineers:

> **What skills are employers asking for in Data Engineer roles, and how often do they appear?**

The project implements a realistic, production-style data pipeline:

| Layer | What it does |
|-------|--------------|
| **Extract** | Pulls job listings from the Adzuna API (India region, keyword: `data engineer`) |
| **Raw backup** | Saves timestamped JSON snapshots to `raw_data/` as an audit trail and data lake |
| **Load** | Bulk-inserts jobs into PostgreSQL with automatic deduplication |
| **Transform (dbt)** | Cleans raw data in staging models and builds a skill-frequency mart |

Each run of the Python pipeline is idempotent at the database level: re-scraping the same jobs does not create duplicates thanks to a `UNIQUE` constraint on `source_id` and `ON CONFLICT DO NOTHING` inserts.

---

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────────┐
│  Adzuna API     │────▶│  Python Pipeline │────▶│  raw_data/          │
│  (JSON)         │     │  (main.py)       │     │  (JSON snapshots)   │
└─────────────────┘     └────────┬─────────┘     └─────────────────────┘
                                 │
                                 ▼
                        ┌─────────────────┐
                        │  PostgreSQL     │
                        │  raw_jobs       │
                        └────────┬────────┘
                                 │
                                 ▼
                        ┌─────────────────┐
                        │  dbt            │
                        │  stg_jobs       │  (view)
                        │  mart_job_skills│  (table)
                        └─────────────────┘
```

### Pipeline Steps (Python)

1. **Scrape** — `scrapers/adzuna_scraper.py` paginates through the Adzuna API and standardizes each job into a common schema.
2. **Save raw JSON** — `utils/io_utils.py` writes a timestamped file like `raw_data/adzuna_jobs_2026-04-14_18-38-25.json`.
3. **Load to Postgres** — `db/loader.py` bulk-inserts rows into `raw_jobs`, skipping duplicates.

### Transformation Steps (dbt)

1. **`stg_jobs`** — Cleans and enriches raw job data (trimming, null handling, salary midpoint).
2. **`mart_job_skills`** — Scans job descriptions for common DE skills and aggregates frequency counts and percentages.

---

## Tech Stack

| Component | Technology |
|-----------|------------|
| Language | Python 3 |
| HTTP client | `requests` |
| Database | PostgreSQL |
| DB driver | `psycopg2-binary` |
| Transformations | [dbt Core](https://docs.getdbt.com/) |
| Data source | [Adzuna Jobs API](https://developer.adzuna.com/docs/search) |

---

## Project Structure

```
level_3/
├── main.py                    # Pipeline orchestrator (extract → save → load)
├── config.py                  # Adzuna API, Postgres, and output settings
├── requirements.txt           # Python dependencies
│
├── scrapers/
│   └── adzuna_scraper.py      # Adzuna API client and job standardization
│
├── utils/
│   └── io_utils.py            # JSON/CSV file I/O with timestamped filenames
│
├── db/
│   ├── schema.sql             # PostgreSQL table definition (run once)
│   └── loader.py              # Bulk insert with deduplication
│
├── raw_data/                  # Timestamped JSON snapshots (generated)
│
└── de_pulse_dbt/              # dbt project for transformations
    ├── dbt_project.yml
    └── models/
        ├── sources.yml        # Declares raw_jobs as a dbt source
        ├── staging/
        │   └── stg_jobs.sql   # Cleaned job data (materialized as view)
        └── mart/
            └── mart_job_skills.sql  # Skill frequency analysis (materialized as table)
```

---

## Prerequisites

Before running the project, ensure you have:

1. **Python 3.10+** installed
2. **PostgreSQL** running locally (or accessible remotely)
3. **Adzuna API credentials** — register at [developer.adzuna.com](https://developer.adzuna.com/)
4. **dbt Core** installed and configured with a `profiles.yml` pointing to the same PostgreSQL database

---

## Setup

### 1. Clone and install Python dependencies

```bash
cd level_3
pip install -r requirements.txt
```

### 2. Create the PostgreSQL database and table

Create a database named `de_pulse` (or your preferred name), then run the schema script once:

```bash
psql -U postgres -d de_pulse -f db/schema.sql
```

Alternatively, execute `db/schema.sql` in a SQL client such as DBeaver or pgAdmin.

### 3. Configure environment variables (recommended)

Set credentials via environment variables rather than editing `config.py`:

```bash
# Adzuna API
export ADZUNA_APP_ID="your_app_id"
export ADZUNA_APP_KEY="your_app_key"

# PostgreSQL
export DB_HOST="localhost"
export DB_PORT="5432"
export DB_NAME="de_pulse"
export DB_USER="postgres"
export DB_PASSWORD="your_password"
```

On Windows PowerShell:

```powershell
$env:ADZUNA_APP_ID="your_app_id"
$env:ADZUNA_APP_KEY="your_app_key"
$env:DB_PASSWORD="your_password"
```

### 4. Configure dbt

Create or update `~/.dbt/profiles.yml` with a profile named `de_pulse_dbt`:

```yaml
de_pulse_dbt:
  target: dev
  outputs:
    dev:
      type: postgres
      host: localhost
      port: 5432
      user: postgres
      password: your_password
      dbname: de_pulse
      schema: public
      threads: 4
```

---

## Configuration

All settings live in `config.py` and can be overridden with environment variables.

### Adzuna API Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `ADZUNA_APP_ID` | env or fallback | Your Adzuna application ID |
| `ADZUNA_APP_KEY` | env or fallback | Your Adzuna application key |
| `ADZUNA_COUNTRY` | `in` | Country code for job search (India) |
| `SEARCH_KEYWORD` | `data engineer` | Search query |
| `RESULTS_PER_PAGE` | `50` | Jobs per API page |
| `MAX_PAGES` | `4` | Maximum pages to fetch per run (~200 jobs) |
| `REQUEST_DELAY` | `1.0` | Seconds between paginated requests |
| `REQUEST_TIMEOUT` | `15` | HTTP timeout in seconds |

### Database Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `DB_HOST` | `localhost` | PostgreSQL host |
| `DB_PORT` | `5432` | PostgreSQL port |
| `DB_NAME` | `de_pulse` | Database name |
| `DB_USER` | `postgres` | Database user |
| `DB_PASSWORD` | `password` | Database password |

### Output Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `RAW_DATA_DIR` | `./raw_data` | Directory for JSON backups |
| `OUTPUT_FORMAT` | `json` | Raw file format (`json` or `csv`) |

---

## Running the Pipeline

### Step 1: Run the Python ingestion pipeline

```bash
python main.py
```

Expected output includes:

- Number of jobs scraped from Adzuna
- Path to the saved JSON snapshot
- Insert/skip/error counts for the database load
- Total job count in `raw_jobs`

Example log summary:

```
Pipeline complete.
  This run  → inserted: 142, skipped: 58, errors: 0
  Total jobs in DB → 350
```

### Step 2: Run dbt transformations

```bash
cd de_pulse_dbt
dbt run
```

This builds:

- `stg_jobs` — a **view** over cleaned job data
- `mart_job_skills` — a **table** with skill frequency rankings

Optional: run dbt tests if you add them later:

```bash
dbt test
```

### Step 3: Query results

Example — top skills by job count:

```sql
SELECT skill, job_count, pct_of_jobs
FROM mart_job_skills
ORDER BY job_count DESC
LIMIT 10;
```

---

## Database Schema

The `raw_jobs` table stores one row per unique job posting.

| Column | Type | Description |
|--------|------|-------------|
| `id` | `SERIAL` | Auto-incrementing primary key |
| `source_id` | `TEXT UNIQUE` | Deduplication key (`adzuna_<job_id>`) |
| `title` | `TEXT` | Job title |
| `company` | `TEXT` | Company name |
| `location` | `TEXT` | Job location (comma-separated areas) |
| `description` | `TEXT` | Full job description |
| `experience` | `TEXT` | Experience requirement (reserved) |
| `salary_min` | `NUMERIC` | Minimum salary (nullable) |
| `salary_max` | `NUMERIC` | Maximum salary (nullable) |
| `contract_type` | `TEXT` | Job category / contract type |
| `contract_time` | `TEXT` | Full-time / part-time |
| `job_url` | `TEXT` | Link to the job posting |
| `created` | `TEXT` | When Adzuna posted the job |
| `scraped_at` | `TIMESTAMPTZ` | When the pipeline scraped the job |
| `source` | `TEXT` | Data source identifier (`adzuna`) |
| `inserted_at` | `TIMESTAMPTZ` | When the row was inserted (auto) |

**Indexes:**

- `idx_raw_jobs_source_id` — fast deduplication lookups
- `idx_raw_jobs_scraped_at` — time-based queries

---

## dbt Transformations

### Source: `raw_jobs`

Defined in `de_pulse_dbt/models/sources.yml` as the upstream table populated by the Python loader.

### Staging: `stg_jobs`

Materialized as a **view**. Responsibilities:

- Trim whitespace from text fields
- Convert empty strings to `NULL` for company and location
- Compute `salary_mid` as the midpoint when both min and max are present
- Filter out rows missing `source_id`

### Mart: `mart_job_skills`

Materialized as a **table**. Responsibilities:

- Lowercase job descriptions for case-insensitive matching
- Flag presence of 19 common data engineering skills (Python, SQL, Spark, Kafka, Airflow, dbt, Docker, AWS, Azure, GCP, BigQuery, Snowflake, Databricks, Pandas, Kubernetes, Redshift, Hadoop, Scala, Java, Tableau)
- Unpivot skill flags into rows
- Calculate `job_count` and `pct_of_jobs` for each skill

Output columns:

| Column | Description |
|--------|-------------|
| `skill` | Skill keyword |
| `job_count` | Number of jobs mentioning the skill |
| `pct_of_jobs` | Percentage of all staged jobs |

---

## Data Flow Example

### Raw JSON record (extract layer)

Each scraped job is standardized before storage:

```json
{
  "source_id": "adzuna_5616719089",
  "title": "Data Engineer",
  "company": "Inspire Brands Hyderabad Support Center",
  "location": "India, Telangana, Hyderabad",
  "description": "... Python, Snowflake, SQL, Azure ...",
  "salary_min": null,
  "salary_max": null,
  "contract_type": "IT Jobs",
  "contract_time": "Full-time",
  "job_url": "https://www.adzuna.in/land/ad/5616719089?...",
  "created": "2026-02-06T08:21:52Z",
  "scraped_at": "2026-04-14T13:08:15.843161+00:00",
  "source": "adzuna"
}
```

Raw files also include metadata:

```json
{
  "metadata": {
    "total_records": 200,
    "generated_at": "2026-04-14T18:38:25.521208",
    "source": "adzuna.com"
  },
  "jobs": [ ... ]
}
```

### Deduplication strategy

Jobs are uniquely identified by `source_id` (prefixed Adzuna job ID). The loader uses:

```sql
INSERT INTO raw_jobs (...)
VALUES (...)
ON CONFLICT (source_id) DO NOTHING
```

Re-running the pipeline safely skips jobs already in the database.

---

## Design Principles

This project follows common data engineering practices:

1. **APIs over scraping** — Adzuna's structured JSON API avoids fragile HTML parsing and anti-bot issues.
2. **Raw data is sacred** — JSON snapshots are always saved before loading to the database, preserving an audit trail.
3. **Separation of concerns** — Each module has a single responsibility (`scraper`, `loader`, `io_utils`, dbt models).
4. **Idempotent loads** — Duplicate jobs are handled at the database level, not in application logic.
5. **Layered transformations** — Raw → staging → mart mirrors real-world warehouse patterns.
6. **Bulk operations** — `execute_values` for fast PostgreSQL inserts.

---

## Troubleshooting

### No jobs collected

- Verify `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` are set correctly.
- Check network connectivity and API rate limits.
- Review logs for HTTP errors or empty API responses.

### Database connection errors

- Confirm PostgreSQL is running and credentials in `config.py` / env vars are correct.
- Ensure the `de_pulse` database exists and `db/schema.sql` has been applied.

### All jobs skipped on insert

- This is normal if jobs were already loaded in a previous run (deduplication working as intended).

### dbt run fails

- Verify `profiles.yml` exists at `~/.dbt/profiles.yml` with profile name `de_pulse_dbt`.
- Confirm `raw_jobs` contains data (`SELECT COUNT(*) FROM raw_jobs`).
- Run `dbt debug` to validate the connection.

### Salary fields are mostly NULL

- Many Adzuna listings do not disclose salary. This is expected in the source data.

---

## License

This project is intended for educational use as part of the DE Pulse data engineering curriculum.
