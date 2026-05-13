from __future__ import annotations

from datetime import datetime, timezone


def parse_date(value: str | None, assume_utc: bool = True) -> str | None:
    """Parse a date/time string and return a normalized ISO timestamp."""
    if value is None:
        return None

    text = value.strip()
    if text == "":
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        if "T" not in text:
            parsed = datetime.fromisoformat(text).replace(hour=0, minute=0, second=0)
        else:
            parsed = datetime.fromisoformat(text)
    except ValueError:
        return None

    if parsed.tzinfo is None and assume_utc:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.isoformat()
