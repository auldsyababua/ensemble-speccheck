# Date Parsing

`parse_date(value, assume_utc=True)` parses user-facing date strings and returns
a normalized ISO timestamp string or `None`.

- Accept `YYYY-MM-DD`.
- Accept ISO datetimes.
- Treat a trailing `Z` as UTC.
- Strip surrounding whitespace.
- Return `None` for empty or invalid dates.
- When no timezone is provided and `assume_utc` is true, attach UTC.

Underspecified edge cases: ambiguous local date formats, timezone preservation,
naive datetime handling when `assume_utc` is false, leap-day failures, and
whether date-only values should include midnight.
