import json

from db import save_failed_event, upsert_company
from events import normalize_event, validate_event

def process_message(connection, message_id, body, embedder):
    try:
        event = json.loads(body)
        validate_event(event)
        event = normalize_event(event)

    except (ValueError, UnicodeDecodeError) as error:
        with connection.transaction(), connection.cursor() as cursor:
            save_failed_event(cursor, message_id, body, error)

        return "failed"
    embedding = embedder.embed(
        event["data"].get("natureOfBusiness")
    )


    with connection.transaction(), connection.cursor() as cursor:
        rows_changed = upsert_company(cursor, event, embedding)
        return "updated" if rows_changed else "skipped"
