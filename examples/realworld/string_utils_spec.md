# Path Normalization

`normalize_path(path, keep_trailing=False)` returns a stable slash-separated
path key.

- Convert backslashes to forward slashes.
- Collapse repeated slashes.
- Ignore `.` path segments.
- Resolve simple `..` segments within the path.
- Trim surrounding whitespace before normalization.
- Preserve a trailing slash only when `keep_trailing` is true.

Underspecified edge cases: `None`, paths that resolve above root, Unicode path
segments, whether empty input should become `""` or `"."`, and whether absolute
root should preserve exactly one slash.
