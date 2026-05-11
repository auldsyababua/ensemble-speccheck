from __future__ import annotations

from urllib.parse import urlsplit


def parse_url(url: str) -> dict[str, object]:
    """Parse a URL-ish string into normalized pieces used by link validation."""
    if url is None:
        raise TypeError("url must be a string")

    value = url.strip()
    if value == "":
        return {"scheme": "", "host": "", "port": None, "path": "", "query": ""}

    if "://" not in value and not value.startswith("//"):
        value = "https://" + value

    parts = urlsplit(value)
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower()
    port = parts.port
    path = parts.path or "/"
    return {
        "scheme": scheme,
        "host": host,
        "port": port,
        "path": path,
        "query": parts.query,
    }
