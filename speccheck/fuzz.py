from __future__ import annotations

from .models import Spec, TestCase


REGEX_PATTERNS = [
    "",
    "a",
    "b",
    ".",
    "a.",
    ".a",
    "a*",
    "a+",
    "a?",
    "ab",
    "a*b",
    "ab*",
    "a+b",
    ".*",
    "a.*b",
    "^a$",
    "[ab]",
    "a|b",
    "\\d+",
]

REGEX_TEXTS = ["", "a", "b", "aa", "ab", "ba", "bbb", "cab", "aab", "acb", ".", "1", "abc", "\n"]


def generate_regex_cases(spec: Spec, seed_cases: list[TestCase], limit: int = 200) -> list[TestCase]:
    if spec.domain != "regex":
        raise ValueError("regex case generation requires a regex-like spec")

    cases: list[TestCase] = []
    seen: set[tuple[str, str]] = set()

    def add(case: TestCase) -> None:
        key = (case.pattern, case.text)
        if key not in seen and len(cases) < limit:
            seen.add(key)
            cases.append(case)

    for case in seed_cases:
        add(case)

    for pattern, text, reason in _curated_edges():
        add(TestCase(pattern=pattern, text=text, source="fuzz", reason=reason))

    for pattern in REGEX_PATTERNS:
        for text in REGEX_TEXTS:
            add(TestCase(pattern=pattern, text=text, source="fuzz", reason=_reason_for(pattern, text)))
            if len(cases) >= limit:
                return cases

    return cases


def _curated_edges() -> list[tuple[str, str, str]]:
    return [
        ("", "", "empty pattern and empty input"),
        ("a", "ba", "substring boundary"),
        (".", "", "dot against empty input"),
        ("a*", "", "star permits zero repetitions"),
        ("a+", "", "plus requires at least one repetition"),
        ("a?", "", "optional permits zero repetitions"),
        ("^a$", "a", "anchor handling"),
        ("[ab]", "a", "character class ambiguity"),
        ("a|b", "a", "alternation ambiguity"),
        ("\\d+", "1", "escape handling"),
    ]


def _reason_for(pattern: str, text: str) -> str:
    labels: list[str] = []
    if text == "":
        labels.append("empty input")
    if pattern == "":
        labels.append("empty pattern")
    if any(char in pattern for char in ".*+?"):
        labels.append("metacharacter handling")
    if pattern.startswith("^") or pattern.endswith("$"):
        labels.append("anchor handling")
    if any(char in pattern for char in "[]|\\"):
        labels.append("advanced regex feature")
    if pattern and pattern in text and pattern != text:
        labels.append("substring boundary")
    return ", ".join(labels) or "baseline"
