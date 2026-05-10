from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class Spec:
    path: Path
    title: str
    body: str
    domain: str
    declared_terms: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class TestCase:
    pattern: str
    text: str
    expected: Optional[bool] = None
    source: str = "fuzz"
    reason: str = ""

    def key(self) -> tuple[str, str, Optional[bool]]:
        return (self.pattern, self.text, self.expected)

    def display_input(self) -> str:
        return self.text.encode("unicode_escape").decode("ascii")


@dataclass(frozen=True)
class CandidateResult:
    candidate: str
    matched: Optional[bool]
    error: Optional[str] = None

    def outcome_key(self) -> str:
        if self.error:
            return f"error:{self.error}"
        return f"match:{str(bool(self.matched)).lower()}"


@dataclass(frozen=True)
class Candidate:
    name: str
    implementation_class: str
    description: str
    evaluator: object

    def run(self, case: TestCase) -> CandidateResult:
        try:
            matched = bool(self.evaluator(case.pattern, case.text))
            return CandidateResult(candidate=self.name, matched=matched)
        except Exception as exc:  # Keep one broken implementation from stopping the ensemble.
            return CandidateResult(
                candidate=self.name,
                matched=None,
                error=f"{type(exc).__name__}:{exc}",
            )


@dataclass(frozen=True)
class Disagreement:
    case: TestCase
    results: dict[str, CandidateResult]
    output_groups: dict[str, list[str]]
    features: list[str]
    expected_mismatches: list[str] = field(default_factory=list)

    def has_candidate_disagreement(self) -> bool:
        return len(self.output_groups) > 1
