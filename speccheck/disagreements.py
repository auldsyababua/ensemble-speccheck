from __future__ import annotations

from collections import Counter

from .models import Candidate, CandidateResult, Disagreement, TestCase


def evaluate_case(candidates: list[Candidate], case: TestCase) -> dict[str, CandidateResult]:
    return {candidate.name: candidate.run(case) for candidate in candidates}


def find_disagreements(candidates: list[Candidate], cases: list[TestCase]) -> list[Disagreement]:
    findings: list[Disagreement] = []
    for case in cases:
        results = evaluate_case(candidates, case)
        groups = group_outputs(results)
        mismatches = expected_mismatches(case, results)
        if len(groups) > 1 or mismatches:
            findings.append(
                Disagreement(
                    case=case,
                    results=results,
                    output_groups=groups,
                    features=case_features(case),
                    expected_mismatches=mismatches,
                )
            )
    return findings


def dedupe_disagreements(disagreements: list[Disagreement]) -> list[Disagreement]:
    deduped: list[Disagreement] = []
    seen: set[tuple[object, ...]] = set()
    for item in disagreements:
        key = (
            item.case.pattern,
            item.case.text,
            tuple((outcome, tuple(names)) for outcome, names in sorted(item.output_groups.items())),
        )
        if key not in seen:
            seen.add(key)
            deduped.append(item)
    return deduped


def group_outputs(results: dict[str, CandidateResult]) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for name, result in results.items():
        groups.setdefault(result.outcome_key(), []).append(name)
    return dict(sorted(groups.items(), key=lambda item: item[0]))


def expected_mismatches(case: TestCase, results: dict[str, CandidateResult]) -> list[str]:
    if case.expected is None:
        return []
    mismatches: list[str] = []
    for name, result in results.items():
        if result.matched is None or result.matched != case.expected:
            mismatches.append(name)
    return mismatches


def majority_outcome(groups: dict[str, list[str]]) -> str:
    counts = Counter({outcome: len(names) for outcome, names in groups.items()})
    return counts.most_common(1)[0][0]


def case_features(case: TestCase) -> list[str]:
    pattern = case.pattern
    features: list[str] = []
    if pattern == "":
        features.append("empty pattern")
    if case.text == "":
        features.append("empty input")
    if "." in pattern:
        features.append("dot wildcard")
    if "*" in pattern:
        features.append("star quantifier")
    if "+" in pattern:
        features.append("plus quantifier")
    if "?" in pattern:
        features.append("optional quantifier")
    if "[" in pattern or "]" in pattern:
        features.append("character classes")
    if "|" in pattern:
        features.append("alternation")
    if "\\" in pattern:
        features.append("escaping")
    if pattern.startswith("^") or pattern.endswith("$"):
        features.append("anchors")
    if pattern and pattern in case.text and pattern != case.text:
        features.append("substring matching")
    return features or ["literal baseline"]
