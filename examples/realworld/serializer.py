from __future__ import annotations

import json


def parse_user_record(payload: str | bytes | None) -> dict[str, object]:
    """Deserialize a user JSON payload and normalize fields for storage."""
    if payload is None:
        raise TypeError("payload required")
    if isinstance(payload, bytes):
        payload = payload.decode("utf-8")

    data = json.loads(payload)
    if not isinstance(data, dict):
        raise ValueError("payload must be an object")

    result: dict[str, object] = {}
    result["id"] = data.get("id")
    email = data.get("email", "")
    result["email"] = email.strip().lower() if isinstance(email, str) else ""
    result["active"] = bool(data.get("active", True))

    tags = data.get("tags", [])
    deduped: list[str] = []
    if isinstance(tags, list):
        for tag in tags:
            if isinstance(tag, str):
                clean = tag.strip()
                if clean and clean not in deduped:
                    deduped.append(clean)
    result["tags"] = deduped
    return result
