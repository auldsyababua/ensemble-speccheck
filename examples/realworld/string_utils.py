from __future__ import annotations


def normalize_path(path: str | None, keep_trailing: bool = False) -> str:
    """Normalize a user-provided slash path for internal routing keys."""
    if path is None:
        return ""

    value = path.replace("\\", "/").strip()
    if value == "":
        return ""

    absolute = value.startswith("/")
    trailing = keep_trailing and value.endswith("/")
    parts: list[str] = []
    for part in value.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if parts:
                parts.pop()
            continue
        parts.append(part)

    normalized = "/".join(parts)
    if absolute:
        normalized = "/" + normalized
    if trailing and normalized not in ("", "/"):
        normalized += "/"
    return normalized or ("/" if absolute else "")
