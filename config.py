import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# config.py
# Two new things vs Level 1: DB_CONFIG for Postgres, and we keep the
# Adzuna settings exactly as they were.

# -----------------------------------------------------------------------
# ADZUNA API — same as Level 1
# -----------------------------------------------------------------------
ADZUNA_APP_ID  = os.getenv("ADZUNA_APP_ID",  "86a00766")
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY", "d73179b94e52d467f961c2ef6f83c4ae")

ADZUNA_BASE_URL  = "https://api.adzuna.com/v1/api/jobs"
ADZUNA_COUNTRY   = "in"
SEARCH_KEYWORD   = "data engineer"
RESULTS_PER_PAGE = 50
MAX_PAGES        = 4

REQUEST_DELAY    = 1.0
REQUEST_TIMEOUT  = 15

# -----------------------------------------------------------------------
# POSTGRES — new in Level 2
# -----------------------------------------------------------------------
# psycopg2.connect(**DB_CONFIG) unpacks this dict as keyword arguments.
# Equivalent to: psycopg2.connect(host="localhost", port=5432, ...)
#
# Change password to whatever you set during Postgres installation.
# -----------------------------------------------------------------------
DB_CONFIG = {
    "host":     os.getenv("DB_HOST",     "localhost"),
    "port":     int(os.getenv("DB_PORT", "5432")),
    "dbname":   os.getenv("DB_NAME",     "de_pulse"),
    "user":     os.getenv("DB_USER",     "postgres"),
    "password": os.getenv("DB_PASSWORD", "password"),
}

# -----------------------------------------------------------------------
# OUTPUT — same as Level 1
# We still save raw JSON files as backup even though Postgres is primary.
# -----------------------------------------------------------------------
RAW_DATA_DIR  = os.path.join(os.path.dirname(__file__), "raw_data")
OUTPUT_FORMAT = "json"
