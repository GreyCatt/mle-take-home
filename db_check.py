from db import get_connection, upsert_company
import json

event = {
    "type": "company-upserted",
    "registrationNumber": "TEST-001",
    "updatedAt": "2026-11-26T12:11:00+08:00",
    "data": {
        "companyName": "Practice Bakery",
        "natureOfBusiness": "Operates a bakery and café",
        "state": "Selangor",
        "industry": "Food & Beverage",
    },
}

with get_connection() as connection:
    rows_changed = upsert_company(connection, event)
    print("Rows changed:", rows_changed)