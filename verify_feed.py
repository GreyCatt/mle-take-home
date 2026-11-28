import json
from pathlib import Path
from datetime import datetime
from events import validate_event, normalize_event
from db import get_connection

latest = {}
accepted = 0
rejected = 0

for line in Path("data/feed.jsonl").read_text(
    encoding="utf-8"
).splitlines():
    try:
        event = json.loads(line)
        validate_event(event)
        event = normalize_event(event)
    except ValueError:
        rejected += 1
        continue

    accepted += 1

    registration_number = event["registrationNumber"]
    timestamp = datetime.fromisoformat(event["updatedAt"])

    previous = latest.get(registration_number)

    if previous is None:
        latest[registration_number] = event
    else:
        previous_timestamp = datetime.fromisoformat(
            previous["updatedAt"]
        )

        if timestamp > previous_timestamp:
            latest[registration_number] = event
    other_ids = [
        registration_number
        for registration_number in latest
        if not registration_number.startswith("SYN-")
    ]


with get_connection() as connection:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT registration_number, company_name,
                   nature_of_business, state, industry, updated_at
            FROM companies
            WHERE registration_number LIKE 'SYN-%'
            """
        )
        stored = {
            row[0]: row[1:]
            for row in cursor.fetchall()
        }

missing = set(latest) - set(stored)
unexpected = set(stored) - set(latest)
mismatched = []

for registration_number in set(latest) & set(stored):
    event = latest[registration_number]
    data = event["data"]

    expected = (
        data.get("companyName"),
        data.get("natureOfBusiness"),
        data.get("state"),
        data.get("industry"),
        datetime.fromisoformat(event["updatedAt"]),
    )

    if stored[registration_number] != expected:
        mismatched.append(registration_number)

print("Missing companies:", len(missing))
print("Unexpected companies:", len(unexpected))
print("Mismatched companies:", len(mismatched))
print("Mismatch examples:", mismatched[:10])


print("IDs without SYN- prefix:", len(other_ids))
print("Examples:", other_ids[:10])
print("Accepted:", accepted)
print("Rejected:", rejected)
print("Total:", accepted + rejected)
print("Unique accepted companies:", len(latest))