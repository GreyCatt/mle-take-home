CREATE TABLE IF NOT EXISTS companies (
    registration_number TEXT PRIMARY KEY,
    company_name TEXT,
    nature_of_business TEXT,
    state TEXT,
    industry TEXT,
    updated_at TIMESTAMPTZ NOT NULL
);


CREATE TABLE IF NOT EXISTS failed_events (
    message_id TEXT PRIMARY KEY,
    body BYTEA NOT NULL,
    error TEXT NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE EXTENSION IF NOT EXISTS vector;

ALTER TABLE companies
ADD COLUMN IF NOT EXISTS embedding vector(384);