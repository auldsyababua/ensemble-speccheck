from __future__ import annotations


def validate_config(config: dict[str, object] | None) -> dict[str, object]:
    """Validate and normalize a service config dictionary."""
    errors: list[str] = []
    normalized: dict[str, object] = {}

    if config is None:
        return {"ok": False, "errors": ["config required"], "normalized": normalized}

    host = config.get("host")
    if isinstance(host, str) and host.strip():
        normalized["host"] = host.strip()
    else:
        errors.append("host required")

    port = config.get("port", 80)
    if isinstance(port, str) and port.isdigit():
        port = int(port)
    if isinstance(port, int) and 1 <= port <= 65535:
        normalized["port"] = port
    else:
        errors.append("port must be 1..65535")

    debug = config.get("debug", False)
    if isinstance(debug, bool):
        normalized["debug"] = debug
    else:
        errors.append("debug must be boolean")

    timeout = config.get("timeout", 30.0)
    if isinstance(timeout, (int, float)) and timeout > 0:
        normalized["timeout"] = float(timeout)
    else:
        errors.append("timeout must be positive")

    return {"ok": not errors, "errors": errors, "normalized": normalized}
