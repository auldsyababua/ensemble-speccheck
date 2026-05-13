# Real-World Evaluation

This evaluation was produced from local runs on May 11, 2026 using:

```bash
python3 speccheck.py --target <example.py::function> \
  --spec <example_spec.md> \
  --tests <example_tests.json> \
  --mode spec_plus_implementation \
  --seed 7 \
  --max-candidates 18 \
  --report-dir reports/<example> \
  --json
```

Observed summaries:

| Example | Cases | Disagreements | Target/test violations | Suggested tests | Most useful surfaced areas |
| --- | ---: | ---: | ---: | ---: | --- |
| `normalize_path` | 21 | 16 | 0 | 3 | dot segments, Unicode, `None` |
| `parse_url` | 15 | 14 | 0 | 2 | Unicode URL pieces, `None` |
| `parse_querystring` | 16 | 13 | 0 | 4 | repeated keys, duplicate values, malformed percent escapes |
| `validate_config` | 10 | 10 | 0 | 2 | `None` config and `None` field values |
| `parse_date` | 12 | 7 | 0 | 5 | date-only timestamps, timezone attachment |
| `can_access` | 48 | 20 | 0 | 4 | empty/unknown actions, `None` user/resource |
| `parse_user_record` | 8 | 3 | 0 | 0 | mostly existing-test coverage; no strong new tests |
| `compute_backoff_delays` | 75 | 20 | 0 | 2 | capped duplicate delays, float precision |

## 1. Which examples produced the most useful findings?

`parse_querystring`, `parse_date`, `normalize_path`, and `compute_backoff_delays`
produced the best findings.

- Querystring parsing found the important first-value vs multi-value question for
  repeated keys and duplicate values.
- Date parsing found date-only vs datetime behavior and timezone attachment.
- Path normalization found dot-segment handling, Unicode normalization, and
  `None` coercion vs rejection.
- Retry/backoff found a real contract question: capped delays intentionally
  repeat, so deduplication is wrong and should be pinned by a regression test.

## 2. Which produced mostly noise?

`validate_config`, `can_access`, and `parse_user_record` were noisier.

- Config validation produced useful `None` findings, but many disagreements were
  broad structural mutations rather than realistic alternatives.
- Permissions logic found empty-action behavior, but boolean inversion is a blunt
  candidate and can dominate unless suggestions are capped.
- Serializer/deserializer behavior had existing tests for the main edge cases,
  so the tool correctly exported no strong new suggested tests.

## 3. What kinds of specs work best?

Specs work best when they name edge policies directly: repeated separators,
blank values, duplicate preservation, timezone defaults, invalid input behavior,
ordering, deduplication, and boundary values.

Short specs with concrete input/output examples are more useful than broad prose.
The tool does not need a perfect formal spec, but it benefits from vocabulary
that points case generation toward real edge regions.

## 4. What kinds of functions are bad fits?

Bad fits are large functions with side effects, external I/O, global state,
wall-clock dependencies, nondeterminism, or complex object graphs that cannot be
represented in JSON exports.

The current prototype is strongest for small pure functions: parsers,
normalizers, validators, serializers, permission predicates, and retry/math
helpers.

## 5. Did disagreement mining find anything surprising?

Yes. The best surprises were not target bugs; they were missing policy tests:

- Should path normalization preserve Unicode exactly, case-fold it, or ASCII-fold
  it?
- Should `a/../b` normalize to `b`, preserve `..`, or reject traversal?
- Should querystring duplicate values remain `["1", "1"]`?
- Should capped retry delays intentionally contain repeated `max_delay` values?
- Should date-only input always attach UTC midnight?

These are PR-review-quality questions because they are concrete and easy to turn
into tests.

## 6. Were generated regression tests genuinely useful?

Some were. The most useful generated tests were minimal and policy-focused:

- `normalize_path("a/../b", False) == "b"`
- `normalize_path("ümlaut/ß", False) == "ümlaut/ß"`
- `parse_querystring("a=1&a=2", False) == {"a": ["1", "2"]}`
- `parse_date("2024-01-02", True) == "2024-01-02T00:00:00+00:00"`
- `compute_backoff_delays(10, 0.1, 2.0, 5.0)` preserving repeated cap values

The generated pytest files should still be reviewed before committing. They are
good drafts, not final authority.

## 7. What would make a real engineer trust this tool?

- Zero target/test violations unless the target truly fails provided tests.
- Clear separation between likely bug, likely ambiguity, weak disagreement, and
  low-signal noise.
- Short suggested-test lists with confidence and exact reproduction snippets.
- Candidate summaries that explain which mutation class caused the signal.
- Deterministic runs with no network or external services.
- Exports that drop directly into a pytest suite after review.

## 8. What would make them ignore it?

- Re-suggesting tests that already exist.
- Large reports dominated by artificial AST mutants.
- Vague labels such as “baseline behavior” without a concrete failure mode.
- Candidate outputs that are hard to compare.
- Too many boolean inversions or exception-only disagreements.
- Any nondeterminism between runs.

## 9. What is the smallest useful internal rollout?

Use it as a non-blocking PR review helper for small pure Python functions.

Start with changed files only, require `--target`, optionally include a small
Markdown spec and existing JSON tests, and attach `speccheck_report.md` as a PR
artifact. Do not fail CI on disagreement yet. Ask reviewers to accept, edit, or
discard generated regression tests manually.

## 10. What are the top 3 blockers to real adoption?

1. Candidate quality: AST mutations are useful but still too blunt. The next
   step is domain-aware mutation selection and stronger suppression of candidates
   that only produce impossible exceptions.
2. Input modeling: signature-based fuzzing needs better type understanding for
   nested dictionaries, enums, dataclasses, and project-specific fixtures.
3. Export confidence: generated pytest output needs cleaner imports, better
   expected-value rendering for non-JSON objects, and optional integration with a
   project’s existing test style.
