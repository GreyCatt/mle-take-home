import psycopg
from pgvector.psycopg import register_vector


def get_connection():
    connection = psycopg.connect(
        "postgresql://postgres:postgres@127.0.0.1:5433/companies",
        connect_timeout=5,
        autocommit=True,
    )

    try:
        register_vector(connection)
    except Exception:
        connection.close()
        raise

    return connection

def upsert_company(cursor, event, embedding):
    cursor.execute(
        """
        INSERT INTO companies (
            registration_number, company_name, nature_of_business,
            state, industry, updated_at, embedding
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (registration_number) DO UPDATE SET
            company_name = EXCLUDED.company_name,
            nature_of_business = EXCLUDED.nature_of_business,
            state = EXCLUDED.state,
            industry = EXCLUDED.industry,
            updated_at = EXCLUDED.updated_at,
            embedding = EXCLUDED.embedding
        WHERE EXCLUDED.updated_at > companies.updated_at
        """,
        (
            event["registrationNumber"],
            event["data"].get("companyName"),
            event["data"].get("natureOfBusiness"),
            event["data"].get("state"),
            event["data"].get("industry"),
            event["updatedAt"],
            embedding,
        ),
    )
    return cursor.rowcount


def save_failed_event(cursor, message_id, body, error):
    cursor.execute(
        """
        INSERT INTO failed_events (message_id, body, error)
        VALUES (%s, %s, %s)
        ON CONFLICT (message_id) DO NOTHING
        """,
        (message_id, body, str(error)),
    )

def find_similar_companies(cursor, registration_number, limit=5):
    cursor.execute(
        """
        SELECT
            candidate.registration_number,
            candidate.company_name,
            candidate.industry,
            candidate.state,
            candidate.embedding <=> source.embedding AS distance
        FROM companies AS candidate
        CROSS JOIN companies AS source
        WHERE source.registration_number = %s
          AND candidate.registration_number <> source.registration_number
          AND candidate.embedding IS NOT NULL
          AND source.embedding IS NOT NULL
        ORDER BY distance ASC, candidate.registration_number ASC
        LIMIT %s
        """,
        (registration_number, limit),
    )
    return cursor.fetchall()

def get_company_embedding_status(cursor, registration_number):
    cursor.execute(
        """
        SELECT embedding IS NOT NULL AS has_embedding
        FROM companies
        WHERE registration_number = %s
        """,
        (registration_number,),
    )

    row = cursor.fetchone()
    return None if row is None else row[0]