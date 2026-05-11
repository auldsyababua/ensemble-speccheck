# URL Parsing

`parse_url(url)` parses user-provided URLs for link validation.

- Trim surrounding whitespace.
- Default a missing scheme to `https`.
- Lowercase the scheme and host.
- Preserve the raw path and query string.
- Return an empty parsed object for empty input.

Underspecified edge cases: protocol-relative URLs, invalid ports, percent
encoding, spaces inside paths, user-info, default port normalization, and whether
empty path should be `""` or `"/"`.
