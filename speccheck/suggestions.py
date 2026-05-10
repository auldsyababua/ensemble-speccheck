from __future__ import annotations

from .disagreements import majority_outcome
from .models import Disagreement, Spec


def suggest_tests(spec: Spec, disagreements: list[Disagreement]) -> list[dict[str, object]]:
    suggestions: list[dict[str, object]] = []
    seen: set[tuple[str, str]] = set()

    for disagreement in disagreements:
        key = (disagreement.case.pattern, disagreement.case.text)
        if key in seen:
            continue
        seen.add(key)
        expected = _suggest_expected(disagreement)
        suggestions.append(
            {
                "kind": "regression",
                "pattern": disagreement.case.pattern,
                "input": disagreement.case.text,
                "suggested_expected": expected,
                "reason": _reason(disagreement, spec),
                "candidate_outputs": {
                    outcome: names for outcome, names in disagreement.output_groups.items()
                },
            }
        )

    feature_names = sorted({feature for item in disagreements for feature in item.features})
    for feature in feature_names:
        if not _feature_is_covered(spec, feature) and feature != "literal baseline":
            suggestions.append(
                {
                    "kind": "spec-clarification",
                    "feature": feature,
                    "suggestion": f"State expected behavior for {feature}.",
                }
            )

    return suggestions[:20]


def _suggest_expected(disagreement: Disagreement) -> bool | None:
    if disagreement.case.expected is not None:
        return disagreement.case.expected
    majority = majority_outcome(disagreement.output_groups)
    if majority == "match:true":
        return True
    if majority == "match:false":
        return False
    return None


def _reason(disagreement: Disagreement, spec: Spec) -> str:
    missing_terms = [feature for feature in disagreement.features if not _feature_is_covered(spec, feature)]
    if disagreement.expected_mismatches:
        return "At least one candidate disagrees with a seeded expected result."
    if missing_terms:
        return "Candidate disagreement touches underspecified behavior: " + ", ".join(missing_terms)
    return "Candidates disagree despite this behavior being mentioned in the spec."


def _feature_is_covered(spec: Spec, feature: str) -> bool:
    if feature in spec.declared_terms:
        return True
    return feature == "substring matching" and "full-string matching" in spec.declared_terms
