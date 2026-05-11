# Serializer / Deserializer Behavior

`parse_user_record(payload)` accepts a JSON string or UTF-8 bytes and returns a
normalized user dictionary.

- Payload must decode to a JSON object.
- Preserve `id` as provided.
- Normalize email by trimming and lowercasing.
- Default `active` to true.
- Normalize tags by trimming, dropping blanks, and deduplicating while preserving
  first-seen order.

Underspecified edge cases: unknown fields, non-string emails, null payloads,
truthiness coercion for `active`, duplicate tag casing, and malformed JSON error
types.
