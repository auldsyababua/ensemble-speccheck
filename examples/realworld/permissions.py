from __future__ import annotations


def can_access(user: dict[str, object] | None, resource: dict[str, object], action: str) -> bool:
    """Return whether a user may perform an action on a resource."""
    if not user or user.get("disabled"):
        return False

    role = user.get("role")
    user_id = user.get("id")
    owner_id = resource.get("owner_id")
    public = bool(resource.get("public"))
    denied = set(resource.get("denied_user_ids", []))

    if user_id in denied:
        return False
    if role == "admin":
        return True
    if action == "read" and public:
        return True
    if user_id == owner_id and action in {"read", "write"}:
        return True
    return False
