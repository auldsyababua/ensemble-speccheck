from __future__ import annotations

import json
from pathlib import Path

from .models import Spec, TestCase


TERM_MARKERS = {
    "full-string matching": ("full string", "entire string", "whole string", "complete input", "fullmatch"),
    "substring matching": ("substring", "search", "contains"),
    "empty input": ("empty string", "empty input", "zero length"),
    "dot wildcard": ("dot", "wildcard", "`.`"),
    "star quantifier": ("star", "zero or more", "`*`", "asterisk"),
    "plus quantifier": ("plus", "one or more", "`+`"),
    "optional quantifier": ("optional", "zero or one", "`?`"),
    "character classes": ("character class", "class", "[]", "`[`"),
    "alternation": ("alternation", "either", "`|`"),
    "anchors": ("anchor", "start of", "end of", "`^`", "`$`"),
    "escaping": ("escape", "backslash"),
    "invalid pattern handling": ("invalid pattern", "syntax error", "malformed"),
}


def load_spec(path: Path) -> Spec:
    body = path.read_text(encoding="utf-8")
    title = path.stem.replace("_", " ").title()
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            title = stripped.lstrip("#").strip() or title
            break

    lowered = body.lower()
    domain = "regex" if any(token in lowered for token in ("regex", "regular expression", "pattern")) else "generic"
    declared_terms = {
        term
        for term, markers in TERM_MARKERS.items()
        if any(marker in lowered for marker in markers)
    }

    return Spec(path=path, title=title, body=body, domain=domain, declared_terms=declared_terms)


def load_seed_tests(path: Path | None) -> list[TestCase]:
    if path is None or not path.exists():
        return []

    raw = json.loads(path.read_text(encoding="utf-8"))
    rows = raw.get("tests", raw) if isinstance(raw, dict) else raw
    cases: list[TestCase] = []
    for index, row in enumerate(rows):
        if "pattern" not in row or "input" not in row:
            raise ValueError(f"seed test {index} must include pattern and input")
        expected = row.get("expected")
        if expected is not None and not isinstance(expected, bool):
            raise ValueError(f"seed test {index} expected must be true, false, or omitted")
        cases.append(
            TestCase(
                pattern=str(row["pattern"]),
                text=str(row["input"]),
                expected=expected,
                source="seed",
                reason=str(row.get("reason", "")),
            )
        )
    return cases
