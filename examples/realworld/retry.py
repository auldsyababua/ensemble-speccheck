from __future__ import annotations


def compute_backoff_delays(
    max_attempts: int,
    base_delay: float = 0.1,
    factor: float = 2.0,
    max_delay: float = 5.0,
) -> list[float]:
    """Return retry delays between attempts for an exponential backoff policy."""
    if max_attempts <= 1:
        return []
    if base_delay <= 0 or factor < 1 or max_delay <= 0:
        raise ValueError("invalid backoff settings")

    delays: list[float] = []
    delay = base_delay
    for _attempt in range(max_attempts - 1):
        delays.append(round(min(delay, max_delay), 6))
        delay *= factor
    return delays
