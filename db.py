import psycopg


def upsert_company(connection, event):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO companies (
                registration_number, company_name, nature_of_business,
                state, industry, updated_at
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (registration_number) DO UPDATE SET
                company_name = EXCLUDED.company_name,
                nature_of_business = EXCLUDED.nature_of_business,
                updated_at = EXCLUDED.updated_at,
                state = EXCLUDED.state,
                industry = EXCLUDED.industry
            WHERE EXCLUDED.updated_at > companies.updated_at
            """,
            (
                event["registrationNumber"],
                event["data"].get("companyName"),
                event["data"].get("natureOfBusiness"),
                event["data"].get("state"),
                event["data"].get("industry"),
                event["updatedAt"],
            ),
        )
        return cursor.rowcount


def get_connection():
    return psycopg.connect(
        "postgresql://postgres:postgres@127.0.0.1:5433/companies",
        connect_timeout=5,
    )