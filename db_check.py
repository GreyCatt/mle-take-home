from db import get_connection
from processing import process_message
from events import validate_event
from embeddings import Embedder

embedder = Embedder()

body = b"""
{
    "type": "company-upserted",
    "registrationNumber": "TEST-001",
    "updatedAt": "2026-11-26T17:00:00+08:00",
    "data": {
        "companyName": "Practice Bakery",
        "natureOfBusiness": "Produces bread and supplies local cafes",
        "state": "Selangor",
        "industry": "Food & Beverage"
    }
}
"""

with get_connection() as connection:
    result = process_message(
        connection,
        message_id="TEST-VALID-001",
        body=body,
        embedder=embedder,
    )
    print(result)