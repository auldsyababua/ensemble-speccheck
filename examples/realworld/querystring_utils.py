from __future__ import annotations

from urllib.parse import parse_qsl


def parse_querystring(query: str | None, keep_blank: bool = False) -> dict[str, object]:
    """Parse a query string into strings or ordered lists for repeated keys."""
    if query is None:
        return {}

    value = query[1:] if query.startswith("?") else query
    pairs = parse_qsl(value, keep_blank_values=keep_blank, strict_parsing=False)
    result: dict[str, object] = {}
    for key, item in pairs:
        if key in result:
            existing = result[key]
            if isinstance(existing, list):
                existing.append(item)
            else:
                result[key] = [existing, item]
        else:
            result[key] = item
    return result
