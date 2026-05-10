# ensemble-speccheck

`ensemble-speccheck` is a local developer tool for finding places where a spec
needs sharper tests or clearer behavior.

It runs several independent candidate implementations against generated and
seeded cases, then reports where the candidates disagree. Those disagreement
regions are useful prompts for PR review, test planning, design review, and bug
triage.

## Quick Start

```bash
python3 speccheck.py --spec examples/regex_spec.md
```

The command writes:

- `reports/speccheck_report.md`
- `reports/speccheck_report.json`

## What It Reports

- Stable behaviors where all candidates agree.
- Ambiguous behaviors where candidates disagree.
- Minimized counterexamples that keep the disagreement.
- Suggested regression tests and spec-clarification notes.
- Underspecified areas touched by disagreement cases.
- Candidate classes with the most minority outputs, errors, or seed mismatches.

## Current MVP Scope

The current MVP is deterministic, standard-library only, and focused on
regex-like matcher specs. It includes:

- A small candidate ensemble for regex matching behavior.
- Deterministic fuzz case generation.
- Differential disagreement detection.
- Simple counterexample minimization.
- Markdown and JSON report generation.

## Project Layout

```text
ensemble-speccheck/
    README.md
    DEVTOOL_PLAN.md
    speccheck.py
    speccheck/
        oracle.py
        candidates.py
        fuzz.py
        minimize.py
        disagreements.py
        reports.py
        suggestions.py
        models.py
    examples/
        regex_spec.md
        regex_seed_tests.json
    reports/
```

## Seed Test Format

```json
[
  {
    "pattern": "a",
    "input": "a",
    "expected": true,
    "reason": "literal full-string match"
  }
]
```

If `--seed-tests` is omitted, the CLI looks for a sibling file named like
`regex_seed_tests.json` next to `regex_spec.md`.

## Development

Run the focused test suite:

```bash
python3 -m unittest tests/test_speccheck.py
```
