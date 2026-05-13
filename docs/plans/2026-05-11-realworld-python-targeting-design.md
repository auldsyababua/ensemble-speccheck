# Real-World Python Targeting Design

## Goal

Extend `ensemble-speccheck` from regex-only toy examples into a local developer workflow that can inspect real Python functions, mine useful disagreement, suggest regression tests, and export review-ready artifacts.

## Architecture

Keep the existing regex workflow intact. Add a separate Python-function workflow that imports a target callable from `path.py::function_name`, extracts its signature, generates deterministic input cases, builds candidate variants around the real implementation, runs differential comparison, scores findings, and writes Markdown, JSON, pytest, and JSON-corpus outputs.

The function workflow uses standard library only. Candidate generation combines AST mutations of the target source with semantic perturbation wrappers for common edge cases: `None`, whitespace, Unicode, ordering, deduplication, boundaries, float precision, timezone handling, and path/query/date-style strings.

## Modes

- `implementation_only`: source of truth is the target implementation plus generated fuzz cases.
- `spec_plus_implementation`: source of truth is the target implementation plus a natural-language spec used to bias cases and ambiguity labels.
- `tests_only`: source of truth is provided tests; no extra fuzz cases are generated.

## Report Shape

Reports should read like useful PR review notes. Every suggested test includes why it matters, the disagreement trigger, likely failure modes, confidence score, and a minimal reproduction snippet. Reports include a dedicated ambiguity analysis section and confidence labels that distinguish likely bugs from ambiguity and low-signal noise.

## Verification

Run:

```bash
python3 -m unittest discover -s tests
python3 speccheck.py --target examples/realworld/string_utils.py::normalize_path --spec examples/realworld/string_utils_spec.md --tests examples/realworld/string_utils_tests.json --mode spec_plus_implementation --seed 7 --max-candidates 12 --report-dir reports/string_utils
```

Then run the tool across the included real-world examples and record observed findings in `REAL_WORLD_EVALUATION.md`.
