# Retry / Backoff Logic

`compute_backoff_delays(max_attempts, base_delay=0.1, factor=2.0, max_delay=5.0)`
returns the delays to wait between attempts.

- `max_attempts` counts the initial attempt plus retries.
- There are `max_attempts - 1` delays.
- Delays grow exponentially by `factor`.
- Each delay is capped at `max_delay`.
- Values are rounded to six decimal places.
- Invalid backoff settings raise `ValueError`.

Underspecified edge cases: whether `max_attempts=0` should raise or return an
empty list, whether `factor=1` is valid, float precision, and whether the cap is
applied before or after appending a delay.
