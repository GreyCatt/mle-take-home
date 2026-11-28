import json
from pathlib import Path

shown = 0

for line in Path("data/feed.jsonl").read_text(encoding="utf-8").splitlines():
    try:
        event = json.loads(line)
    except ValueError:
        continue

    if not isinstance(event, dict):
        continue

    data = event.get("data")
    if not isinstance(data, dict):
        continue

    description = data.get("natureOfBusiness")
    if not isinstance(description, str) or not description.strip():
        continue

    print(description)
    shown += 1

    if shown == 20:
        break