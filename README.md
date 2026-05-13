# ensemble-speccheck

`ensemble-speccheck` is a local developer tool prototype for finding unclear
behavior, missing regression tests, likely edge-case bugs, and underspecified
semantics in small Python functions.

It imports a real target function, generates deterministic edge cases from its
signature, runs the real implementation beside generated candidate variants,
mines disagreements, and writes review-friendly reports plus regression-test
exports.

The original regex-spec MVP still works, but the main workflow is now real
Python function targeting.

## Quick Start

```bash
python3 speccheck.py \
  --target examples/realworld/string_utils.py::normalize_path \
  --spec examples/realworld/string_utils_spec.md \
  --tests examples/realworld/string_utils_tests.json \
  --mode spec_plus_implementation \
  --seed 7 \
  --max-candidates 18 \
  --report-dir reports/string_utils
```

The command writes:

- `reports/string_utils/speccheck_report.md`
- `reports/string_utils/speccheck_report.json`
- `reports/string_utils/generated_regression_tests.py`
- `reports/string_utils/regression_corpus.json`

Use `--json` for a machine-readable terminal summary.

## Modes

- `implementation_only`: infer behavior from the imported implementation and
  generated fuzz cases.
- `spec_plus_implementation`: use the implementation plus a natural-language
  spec to bias edge cases and ambiguity labels.
- `tests_only`: use only the provided JSON tests as the behavior surface.

Python function targets use:

```text
path/to/module.py::function_name
```

Only standard-library Python is required.

## CLI

```text
--target            Python function target as path.py::function
--spec              Optional Markdown/plain-English spec
--tests             Optional JSON function tests
--mode              implementation_only | spec_plus_implementation | tests_only
--seed              Deterministic generation seed
--cases             Maximum cases to evaluate
--max-candidates    Maximum generated candidates to compare
--report-dir        Output directory
--json              Print a JSON terminal summary
```

Legacy regex-spec usage remains available:

```bash
python3 speccheck.py --spec examples/regex_spec.md --seed-tests examples/regex_seed_tests.json
```

## Function Test Format

```json
[
  {
    "name": "collapses repeated slashes",
    "args": ["a//b"],
    "kwargs": {},
    "expected": "a/b",
    "reason": "Repeated separators commonly appear after joining route fragments."
  },
  {
    "name": "rejects none",
    "args": [null],
    "expected_error": "TypeError"
  }
]
```

`args`, `kwargs`, `expected`, `expected_error`, `name`, and `reason` are
supported. Expected values must be JSON-compatible.

## Candidate Generation

The function workflow builds candidates from:

- The real imported implementation.
- AST-level mutations such as comparison flips, boolean operator flips, numeric
  off-by-one changes, and string boundary changes.
- Semantic perturbations for `None`, whitespace, Unicode/case handling, ordering,
  deduplication, float precision, timezone handling, trailing separators, and
  querystring multi-value behavior.
- Small domain-specific candidates for path normalization.

The goal is not to prove correctness. The goal is to expose behavior that should
be reviewed, tested, or specified explicitly.

## Real-World Examples

Included examples live under `examples/realworld/`:

- `string_utils.py::normalize_path`
- `url_utils.py::parse_url`
- `querystring_utils.py::parse_querystring`
- `config_validation.py::validate_config`
- `date_utils.py::parse_date`
- `permissions.py::can_access`
- `serializer.py::parse_user_record`
- `retry.py::compute_backoff_delays`

Each example includes a spec and JSON tests with intentionally underspecified
edge cases.

## What Reports Include

- Clear terminal summary.
- Stable behavior sample.
- Dedicated ambiguity analysis.
- Minimized counterexamples.
- Suggested regression tests written like PR review comments.
- Why each suggested test matters.
- What disagreement triggered it.
- Likely failure modes.
- Confidence score and label.
- Pytest and JSON corpus exports.

## Development

Run tests:

```bash
python3 -m unittest discover -s tests
```

Run a focused workflow:

```bash
python3 speccheck.py --target examples/realworld/retry.py::compute_backoff_delays \
  --spec examples/realworld/retry_spec.md \
  --tests examples/realworld/retry_tests.json \
  --mode spec_plus_implementation \
  --report-dir reports/retry
```
