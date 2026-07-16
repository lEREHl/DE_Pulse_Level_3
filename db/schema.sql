-- db/schema.sql
-- Run this ONCE in DBeaver to set up your table.
-- After that, Python handles everything else.

-- The IF NOT EXISTS means you can run this multiple times safely.
-- It won't crash if the table already exists.

CREATE TABLE IF NOT EXISTS raw_jobs (

    -- Auto-incrementing primary key. Postgres manages this — you never set it manually.
    id              SERIAL PRIMARY KEY,

    -- The job's own ID from Adzuna. This is how we deduplicate.
    -- UNIQUE means Postgres will REJECT any insert that tries to add
    -- a source_id that already exists in the table.
    source_id       TEXT UNIQUE NOT NULL,

    -- Core job fields
    title           TEXT,
    company         TEXT,
    location        TEXT,
    description     TEXT,
    experience      TEXT,

    -- Salary as two separate numbers so you can do math on them later.
    -- NUMERIC allows decimals. NULL means "not disclosed" — common for salary.
    salary_min      NUMERIC,
    salary_max      NUMERIC,

    contract_type   TEXT,
    contract_time   TEXT,
    job_url         TEXT,

    -- When Adzuna says the job was posted
    created         TEXT,

    -- Provenance — when WE scraped it and from where
    scraped_at      TIMESTAMPTZ,     -- TIMESTAMPTZ = timestamp WITH timezone. Always use this.
    source          TEXT DEFAULT 'adzuna',

    -- Automatically records when this row was inserted into OUR database.
    -- DEFAULT means Postgres fills this in — you don't pass it from Python.
    inserted_at     TIMESTAMPTZ DEFAULT NOW()
);

-- An index on source_id speeds up the dedup check.
-- Without this, every insert scans the whole table to check for duplicates.
-- With this, it's a near-instant lookup.
CREATE INDEX IF NOT EXISTS idx_raw_jobs_source_id ON raw_jobs(source_id);

-- Useful for querying "jobs scraped today" or "jobs from this week"
CREATE INDEX IF NOT EXISTS idx_raw_jobs_scraped_at ON raw_jobs(scraped_at);
