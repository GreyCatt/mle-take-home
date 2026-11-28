CREATE TABLE IF NOT EXISTS companies (
    registration_number TEXT PRIMARY KEY,
    company_name TEXT,
    nature_of_business TEXT,
    state TEXT,
    industry TEXT,
    updated_at TIMESTAMPTZ NOT NULL
);
