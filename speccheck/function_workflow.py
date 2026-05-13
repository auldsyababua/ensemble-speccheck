from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .function_candidates import build_function_candidate_ensemble
from .function_fuzz import generate_function_cases
from .function_reports import build_function_report, write_function_reports
from .models import (
    FunctionCandidate,
    FunctionCandidateResult,
    FunctionCase,
    FunctionDisagreement,
    stable_repr,
)
from .oracle import load_spec
from .targets import default_tests_path, import_function_target, load_function_tests


def run_function_workflow(
    target_ref: str,
    mode: str,
    spec_path: Path | None,
    tests_path: Path | None,
    seed: int,
    max_candidates: int,
    case_limit: int,
    report_dir: Path,
) -> dict[str, Any]:
    if mode not in {"implementation_only", "spec_plus_implementation", "tests_only"}:
        raise ValueError(f"unsupported mode: {mode}")

    target = import_function_target(target_ref)
    spec = load_spec(spec_path) if spec_path is not None else None
    if mode == "spec_plus_implementation" and spec is None:
        raise ValueError("spec_plus_implementation mode requires --spec")

    resolved_tests_path = tests_path or default_tests_path(target)
    seed_cases = load_function_tests(resolved_tests_path)
    if mode == "tests_only" and not seed_cases:
        raise ValueError("tests_only mode requires --tests or a sibling *_tests.json file")

    cases = generate_function_cases(
        target=target,
        seed_cases=seed_cases,
        spec=spec,
        limit=case_limit,
        seed=seed,
        mode=mode,
    )
    candidates = build_function_candidate_ensemble(target, max_candidates=max_candidates)
    disagreements = dedupe_function_disagreements(
        [
            minimize_function_disagreement(disagreement, candidates)
            for disagreement in find_function_disagreements(candidates, cases)
        ]
    )
    report = build_function_report(
        target=target,
        spec=spec,
        mode=mode,
        candidates=candidates,
        cases=cases,
        disagreements=disagreements[:20],
        tests_path=resolved_tests_path,
        seed=seed,
    )
    exports = write_function_reports(report, report_dir)
    report["exports"] = {name: str(path) for name, path in exports.items()}
    return report


def find_function_disagreements(
    candidates: list[FunctionCandidate],
    cases: list[FunctionCase],
) -> list[FunctionDisagreement]:
    findings: list[FunctionDisagreement] = []
    candidate_classes = {candidate.name: candidate.implementation_class for candidate in candidates}
    for case in cases:
        results = evaluate_function_case(candidates, case)
        groups = group_function_outputs(results)
        mismatches = expected_mismatches(case, results)
        target_outcome = results.get("target_implementation")
        target_key = target_outcome.outcome_key() if target_outcome else None
        if len(groups) > 1 or mismatches:
            score, label, finding_type = score_disagreement(
                case=case,
                groups=groups,
                expected_mismatches=mismatches,
                target_outcome=target_key,
                candidate_classes=candidate_classes,
            )
            findings.append(
                FunctionDisagreement(
                    case=case,
                    results=results,
                    output_groups=groups,
                    features=function_case_features(case, results),
                    expected_mismatches=mismatches,
                    target_outcome=target_key,
                    confidence_score=score,
                    confidence_label=label,
                    finding_type=finding_type,
                )
            )
    return sorted(findings, key=lambda item: item.confidence_score, reverse=True)


def evaluate_function_case(
    candidates: list[FunctionCandidate],
    case: FunctionCase,
) -> dict[str, FunctionCandidateResult]:
    return {candidate.name: candidate.run(case) for candidate in candidates}


def group_function_outputs(
    results: dict[str, FunctionCandidateResult],
) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for name, result in results.items():
        groups.setdefault(result.outcome_key(), []).append(name)
    return dict(sorted(groups.items(), key=lambda item: item[0]))


def expected_mismatches(
    case: FunctionCase,
    results: dict[str, FunctionCandidateResult],
) -> list[str]:
    mismatches: list[str] = []
    if case.expected_error:
        for name, result in results.items():
            if result.error_type != case.expected_error:
                mismatches.append(name)
        return mismatches

    if not case.has_expected:
        return []

    expected_marker = stable_repr(case.expected)
    for name, result in results.items():
        if result.error_type or stable_repr(result.value) != expected_marker:
            mismatches.append(name)
    return mismatches


def dedupe_function_disagreements(
    disagreements: list[FunctionDisagreement],
) -> list[FunctionDisagreement]:
    deduped: list[FunctionDisagreement] = []
    seen: set[tuple[object, ...]] = set()
    for item in disagreements:
        key = (
            item.case.key(),
            tuple((outcome, tuple(names)) for outcome, names in sorted(item.output_groups.items())),
            tuple(sorted(item.expected_mismatches)),
        )
        if key not in seen:
            seen.add(key)
            deduped.append(item)
    return deduped


def minimize_function_disagreement(
    disagreement: FunctionDisagreement,
    candidates: list[FunctionCandidate],
) -> FunctionDisagreement:
    if disagreement.case.has_expected or disagreement.case.expected_error:
        return disagreement

    current = disagreement.case
    changed = True
    while changed:
        changed = False
        for path, value in _iter_shrinkable_values(current):
            for shrunk in _shrinks(value):
                candidate_case = _replace_case_value(current, path, shrunk)
                if _still_interesting(candidate_case, candidates, disagreement.target_outcome):
                    current = candidate_case
                    changed = True
                    break
            if changed:
                break

    results = evaluate_function_case(candidates, current)
    groups = group_function_outputs(results)
    mismatches = expected_mismatches(current, results)
    target_outcome = results.get("target_implementation")
    candidate_classes = {candidate.name: candidate.implementation_class for candidate in candidates}
    score, label, finding_type = score_disagreement(
        case=current,
        groups=groups,
        expected_mismatches=mismatches,
        target_outcome=target_outcome.outcome_key() if target_outcome else None,
        candidate_classes=candidate_classes,
    )
    return FunctionDisagreement(
        case=current,
        results=results,
        output_groups=groups,
        features=function_case_features(current, results),
        expected_mismatches=mismatches,
        target_outcome=target_outcome.outcome_key() if target_outcome else None,
        confidence_score=score,
        confidence_label=label,
        finding_type=finding_type,
    )


def score_disagreement(
    case: FunctionCase,
    groups: dict[str, list[str]],
    expected_mismatches: list[str],
    target_outcome: str | None,
    candidate_classes: dict[str, str],
) -> tuple[float, str, str]:
    score = 0.35
    target_expected_mismatch = "target_implementation" in expected_mismatches
    if target_expected_mismatch:
        score += 0.45
    elif expected_mismatches:
        score += 0.1
    if case.source == "tests" and target_expected_mismatch:
        score += 0.1
    if target_outcome and target_outcome in groups:
        non_target_groups = [names for outcome, names in groups.items() if outcome != target_outcome]
        if non_target_groups:
            score += 0.15
            differing_names = [name for names in non_target_groups for name in names]
            if differing_names and all(name.startswith("ast_") for name in differing_names):
                score -= 0.2
    classes_in_disagreement = {
        candidate_classes.get(name, "unknown")
        for names in groups.values()
        for name in names
        if name != "target_implementation"
    }
    if len(classes_in_disagreement) >= 3:
        score += 0.1
    if len(groups) == 2 and any(names == ["target_implementation"] for names in groups.values()):
        score += 0.05
    if all(outcome.startswith("error:") for outcome in groups):
        score -= 0.2

    score = max(0.05, min(0.99, round(score, 2)))
    if target_expected_mismatch:
        return score, "high-confidence likely bug", "high-confidence likely bug"
    if expected_mismatches:
        return score, "candidate rejected by provided tests", "weak disagreement"
    if score >= 0.75:
        return score, "high-signal likely ambiguity", "likely ambiguity"
    if score >= 0.55:
        return score, "likely ambiguity", "likely ambiguity"
    if score >= 0.35:
        return score, "weak disagreement", "weak disagreement"
    return score, "low-signal noise", "low-signal noise"


def function_case_features(
    case: FunctionCase,
    results: dict[str, FunctionCandidateResult],
) -> list[str]:
    values = list(case.args) + list(case.kwargs.values())
    text = " ".join(stable_repr(value) for value in values)
    features: list[str] = []
    if any(_contains_none(value) for value in values):
        features.append("None/null handling")
    if "''" in text or '""' in text:
        features.append("empty value handling")
    if any(isinstance(value, str) and value != value.strip() for value in values):
        features.append("whitespace normalization")
    if any(isinstance(value, str) and any(ord(char) > 127 for char in value) for value in values):
        features.append("Unicode handling")
    if any(isinstance(value, str) and ("//" in value or "\\" in value) for value in values):
        features.append("repeated or platform separators")
    if any(isinstance(value, str) and value.endswith(("/", "\\")) for value in values):
        features.append("trailing separator semantics")
    if any(isinstance(value, str) and "/." in value for value in values):
        features.append("dot segment semantics")
    if any(isinstance(value, str) and "://" in value for value in values):
        features.append("URL parsing semantics")
    if any(isinstance(value, str) and ("&" in value or "=" in value or "%" in value) for value in values):
        features.append("querystring parsing semantics")
    if any(isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value.strip()) for value in values):
        features.append("date-only parsing semantics")
    if any(
        isinstance(value, str)
        and "T" in value
        and (value.endswith("Z") or "+" in value or "-" in value[10:])
        for value in values
    ):
        features.append("timezone handling")
    if any(
        isinstance(value, (int, float)) and not isinstance(value, bool) and value in (-1, 0, 1)
        for value in values
    ):
        features.append("numeric boundary condition")
    if any(_has_duplicate_sequence(value) for value in values) or any(
        result.error_type is None and _has_duplicate_sequence(result.value) for result in results.values()
    ):
        features.append("deduplication behavior")
    if _has_meaningful_exception_signal(results):
        features.append("exception behavior")
    return features or ["baseline behavior"]


def _still_interesting(
    case: FunctionCase,
    candidates: list[FunctionCandidate],
    original_target_outcome: str | None,
) -> bool:
    results = evaluate_function_case(candidates, case)
    groups = group_function_outputs(results)
    target = results.get("target_implementation")
    if original_target_outcome and target and target.outcome_key() != original_target_outcome:
        return False
    return len(groups) > 1 or bool(expected_mismatches(case, results))


def _iter_shrinkable_values(case: FunctionCase) -> list[tuple[tuple[str, int | str], Any]]:
    values: list[tuple[tuple[str, int | str], Any]] = []
    for index, value in enumerate(case.args):
        if _shrinks(value):
            values.append((("args", index), value))
    for key, value in case.kwargs.items():
        if _shrinks(value):
            values.append((("kwargs", key), value))
    return values


def _shrinks(value: Any) -> list[Any]:
    if isinstance(value, str):
        shrunk = []
        for index in range(len(value)):
            candidate = value[:index] + value[index + 1 :]
            if candidate != value:
                shrunk.append(candidate)
        if value.strip() != value:
            shrunk.append(value.strip())
        return _dedupe(shrunk)
    if isinstance(value, list):
        return [value[:index] + value[index + 1 :] for index in range(len(value))]
    return []


def _replace_case_value(case: FunctionCase, path: tuple[str, int | str], value: Any) -> FunctionCase:
    args = list(case.args)
    kwargs = dict(case.kwargs)
    container, key = path
    if container == "args":
        args[int(key)] = value
    else:
        kwargs[str(key)] = value
    return FunctionCase(
        name=case.name,
        args=tuple(args),
        kwargs=kwargs,
        expected=case.expected,
        has_expected=case.has_expected,
        expected_error=case.expected_error,
        source=case.source,
        reason=case.reason,
    )


def _contains_none(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, dict):
        return any(_contains_none(inner) for inner in value.values())
    if isinstance(value, (list, tuple, set)):
        return any(_contains_none(inner) for inner in value)
    return False


def _has_duplicate_sequence(value: Any) -> bool:
    if isinstance(value, (list, tuple)):
        markers = [stable_repr(item) for item in value]
        return len(markers) != len(set(markers))
    if isinstance(value, dict):
        return any(_has_duplicate_sequence(inner) for inner in value.values())
    return False


def _has_meaningful_exception_signal(results: dict[str, FunctionCandidateResult]) -> bool:
    for name, result in results.items():
        if not result.error_type:
            continue
        if name == "target_implementation" or not name.startswith("ast_"):
            return True
    return False


def _dedupe(values: list[Any]) -> list[Any]:
    deduped: list[Any] = []
    seen: set[str] = set()
    for value in values:
        marker = stable_repr(value)
        if marker not in seen:
            seen.add(marker)
            deduped.append(value)
    return deduped
