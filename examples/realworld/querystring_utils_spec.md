# Querystring Parsing

`parse_querystring(query, keep_blank=False)` parses HTTP query strings for a
small request helper.

- Accept an optional leading `?`.
- Percent-decode keys and values.
- Decode `+` as a space.
- Preserve repeated keys as ordered lists.
- Drop blank values unless `keep_blank` is true.
- Treat `None` as an empty query.

Underspecified edge cases: malformed percent escapes, flags without `=`, whether
single values and repeated values should have one consistent type, and whether
duplicate values should be deduplicated.
