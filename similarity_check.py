import json

from db import get_connection, find_similar_companies
from embeddings import Embedder
from processing import process_message

embedder = Embedder()

companies = [
    ("TEST-SIM-001", "Bread Bakery", "Produces bread and pastries"),
    ("TEST-SIM-002", "Kedai Roti", "Menghasilkan roti dan pastri"),
    ("TEST-SIM-003", "Dental Clinic", "Provides dental care and orthodontics"),
]

with get_connection() as connection:
    for registration_number, name, description in companies:
        event = {
            "type": "company-upserted",
            "registrationNumber": registration_number,
            "updatedAt": "2026-11-28T12:00:00+08:00",
            "data": {
                "companyName": name,
                "natureOfBusiness": description,
                "state": "Selangor",
                "industry": None,
            },
        }

        result = process_message(
            connection,
            message_id=f"{registration_number}-v1",
            body=json.dumps(event).encode("utf-8"),
            embedder=embedder,
        )
        print(registration_number, result)
    
    with connection.cursor() as cursor:
        results = find_similar_companies(
            cursor,
            registration_number="TEST-SIM-001",
            limit=5,
        )

        for row in results:
            print(row)