from db import get_connection, upsert_company
import json
from events import validate_event

body = b"""
{
    "type": "company-upserted",
    "registrationNumber": "TEST-001",
    "updatedAt": "2026-11-26T14:00:00+08:00",
    "data": {
        "companyName": "Practice Bakery",
        "natureOfBusiness": "Produces bread and supplies local cafes",
        "state": "Selangor",
        "industry": "Food & Beverage"
    }
}
"""


event = json.loads(body)
validate_event(event)


with get_connection() as connection:
    with connection.cursor() as cursor:
        rows_changed = upsert_company(cursor, event)
        print("Rows changed:", rows_changed)