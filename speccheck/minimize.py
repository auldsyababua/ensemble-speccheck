from __future__ import annotations

from .disagreements import evaluate_case, expected_mismatches, group_outputs, case_features
from .models import Candidate, Disagreement, TestCase


def minimize_disagreement(disagreement: Disagreement, candidates: list[Candidate]) -> Disagreement:
    if disagreement.case.expected is not None:
        return disagreement

    current = disagreement.case
    require_candidate_disagreement = disagreement.has_candidate_disagreement()
    require_expected_mismatch = bool(disagreement.expected_mismatches)
    changed = True
    while changed:
        changed = False
        for field_name in ("pattern", "text"):
            value = getattr(current, field_name)
            for index in range(len(value)):
                shrunk_value = value[:index] + value[index + 1 :]
                candidate_case = _replace_case(current, field_name, shrunk_value)
                if _still_interesting(
                    candidate_case,
                    candidates,
                    require_candidate_disagreement=require_candidate_disagreement,
                    require_expected_mismatch=require_expected_mismatch,
                ):
                    current = candidate_case
                    changed = True
                    break
            if changed:
                break

    results = evaluate_case(candidates, current)
    return Disagreement(
        case=current,
        results=results,
        output_groups=group_outputs(results),
        features=case_features(current),
        expected_mismatches=expected_mismatches(current, results),
    )


def _replace_case(case: TestCase, field_name: str, value: str) -> TestCase:
    if field_name == "pattern":
        return TestCase(pattern=value, text=case.text, expected=case.expected, source=case.source, reason=case.reason)
    return TestCase(pattern=case.pattern, text=value, expected=case.expected, source=case.source, reason=case.reason)


def _still_interesting(
    case: TestCase,
    candidates: list[Candidate],
    require_candidate_disagreement: bool,
    require_expected_mismatch: bool,
) -> bool:
    results = evaluate_case(candidates, case)
    groups = group_outputs(results)
    mismatches = expected_mismatches(case, results)
    if require_candidate_disagreement and len(groups) <= 1:
        return False
    if require_expected_mismatch and not mismatches:
        return False
    return len(groups) > 1 or bool(mismatches)
