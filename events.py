from datetime import datetime



def normalize_event(event):
    return {
        **event,
        "registrationNumber": event["registrationNumber"].strip().upper(),
    }


def validate_event(event):
    if not isinstance(event, dict):
        raise ValueError("Event must be a JSON object")


    if event.get("type") != "company-upserted":
        raise ValueError("Unsupported event type")


    registration_number = event.get("registrationNumber")
    if not isinstance(registration_number, str) or not registration_number.strip():
        raise ValueError("registrationNumber must be a non-empty string")


    if not isinstance(event.get("data"), dict):
        raise ValueError("data must be an object")


    updated_at = event.get("updatedAt")
    if not isinstance(updated_at, str):
        raise ValueError("updatedAt must be a timestamp string")


    timestamp = datetime.fromisoformat(updated_at)
    if timestamp.utcoffset() is None:
        raise ValueError("updatedAt must include a timezone")
    
    
    data = event["data"]

    for field in (
        "companyName",
        "natureOfBusiness",
        "state",
        "industry",
    ):
        value = data.get(field)
        if value is not None and not isinstance(value, str):
            raise ValueError(f"data.{field} must be a string or null")