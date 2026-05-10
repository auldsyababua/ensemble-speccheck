# Regex Matcher Spec

The matcher accepts a pattern and an input string and returns whether the pattern
matches the entire input.

Supported pattern features:

- Literal characters match themselves.
- `.` matches any single character except the empty input.
- `*` means zero or more repetitions of the previous token.
- `+` means one or more repetitions of the previous token.
- `?` means zero or one repetition of the previous token.
- `^` and `$` may be used as anchors, but the matcher already uses full string matching.

The spec intentionally does not define character classes, alternation, escapes,
or invalid pattern handling. Those are useful places for this tool to surface
ambiguity before developers add or rely on that behavior.
