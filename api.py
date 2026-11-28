from fastapi import FastAPI, HTTPException, Query
import psycopg

from db import (
    find_similar_companies,
    get_company_embedding_status,
    get_connection,
)

app = FastAPI()


@app.get("/companies/{registration_number}/similar")
def similar_companies(
    registration_number: str,
    limit: int = Query(default=5, ge=1, le=50),
):
    try:
        with get_connection() as connection:
            with connection.transaction(), connection.cursor() as cursor:
                status = get_company_embedding_status(
                    cursor, registration_number
                )

                if status is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Company not found",
                    )

                if status is False:
                    return {
                        "registrationNumber": registration_number,
                        "status": "no_embedding",
                        "recommendations": [],
                    }

                rows = find_similar_companies(
                    cursor, registration_number, limit
                )
    except (psycopg.OperationalError, psycopg.InterfaceError):
        raise HTTPException(
            status_code=503,
            detail="Database temporarily unavailable",
        )

    return {
        "registrationNumber": registration_number,
        "status": "ready",
        "recommendations": [
            {
                "registrationNumber": row[0],
                "companyName": row[1],
                "industry": row[2],
                "state": row[3],
                "distance": row[4],
            }
            for row in rows
        ],
    }