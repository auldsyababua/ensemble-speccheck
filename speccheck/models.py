from __future__ import annotations

from dataclasses import dataclass, field
import inspect
from pathlib import Path
from typing import Any, Callable, Optional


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


@dataclass(frozen=True)
class FunctionTarget:
    ref: str
    module_path: Path
    name: str
    function: Callable[..., Any]
    signature: inspect.Signature
    signature_text: str
    docstring: str
    source: str


@dataclass(frozen=True)
class FunctionCase:
    name: str
    args: tuple[Any, ...] = ()
    kwargs: dict[str, Any] = field(default_factory=dict)
    expected: Any = None
    has_expected: bool = False
    expected_error: str | None = None
    source: str = "fuzz"
    reason: str = ""

    def key(self) -> str:
        return stable_repr({"args": self.args, "kwargs": self.kwargs})


@dataclass(frozen=True)
class FunctionCandidateResult:
    candidate: str
    value: Any = None
    error_type: str | None = None
    error_message: str | None = None

    def outcome_key(self) -> str:
        if self.error_type:
            return f"error:{self.error_type}"
        return f"value:{stable_repr(self.value)}"

    def display(self) -> str:
        if self.error_type:
            return f"{self.error_type}: {self.error_message}"
        return stable_repr(self.value)


@dataclass(frozen=True)
class FunctionCandidate:
    name: str
    implementation_class: str
    description: str
    evaluator: Callable[..., Any]
    source: str = "generated"

    def run(self, case: FunctionCase) -> FunctionCandidateResult:
        try:
            return FunctionCandidateResult(
                candidate=self.name,
                value=self.evaluator(*case.args, **case.kwargs),
            )
        except Exception as exc:  # Keep one broken variant from stopping the ensemble.
            return FunctionCandidateResult(
                candidate=self.name,
                error_type=type(exc).__name__,
                error_message=str(exc),
            )


@dataclass(frozen=True)
class FunctionDisagreement:
    case: FunctionCase
    results: dict[str, FunctionCandidateResult]
    output_groups: dict[str, list[str]]
    features: list[str]
    expected_mismatches: list[str] = field(default_factory=list)
    target_outcome: str | None = None
    confidence_score: float = 0.0
    confidence_label: str = "weak disagreement"
    finding_type: str = "weak disagreement"

    def has_candidate_disagreement(self) -> bool:
        return len(self.output_groups) > 1


def stable_repr(value: Any) -> str:
    """Return a deterministic, JSON-like representation for arbitrary outputs."""
    return repr(_stable_value(value))


def _stable_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            str(key): _stable_value(inner)
            for key, inner in sorted(value.items(), key=lambda item: repr(item[0]))
        }
    if isinstance(value, tuple):
        return {"__tuple__": [_stable_value(inner) for inner in value]}
    if isinstance(value, list):
        return [_stable_value(inner) for inner in value]
    if isinstance(value, set):
        return {"__set__": sorted((_stable_value(inner) for inner in value), key=repr)}
    if hasattr(value, "isoformat") and callable(value.isoformat):
        return {"__type__": type(value).__name__, "isoformat": value.isoformat()}
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return {"__type__": type(value).__name__, "repr": repr(value)}
