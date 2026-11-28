-- Parameters will be supplied by the Python consumer, never string interpolation.
INSERT INTO companies (
    registration_number, company_name, nature_of_business,
    state, industry, updated_at
)
VALUES (
    %(registration_number)s, %(company_name)s, %(nature_of_business)s,
    %(state)s, %(industry)s, %(updated_at)s
)
ON CONFLICT (registration_number) DO UPDATE SET
    company_name = EXCLUDED.company_name,
    nature_of_business = EXCLUDED.nature_of_business,
    state = EXCLUDED.state,
    industry = EXCLUDED.industry,
    updated_at = EXCLUDED.updated_at
WHERE EXCLUDED.updated_at > companies.updated_at;
