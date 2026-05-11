# Config Validation

`validate_config(config)` validates a small service config and returns
`{"ok": bool, "errors": list, "normalized": dict}`.

- `host` is required and trimmed.
- `port` defaults to `80` and must be in `1..65535`.
- Numeric string ports may be coerced to integers.
- `debug` defaults to false and must be boolean.
- `timeout` defaults to `30.0` and must be positive.

Underspecified edge cases: unknown keys, `None` config, whether string coercion
should apply beyond `port`, error ordering, and whether all errors should be
reported or validation should stop at the first error.
