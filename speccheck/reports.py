from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .disagreements import evaluate_case, group_outputs, majority_outcome
from .models import Candidate, Disagreement, Spec, TestCase


def build_report(
    spec: Spec,
    candidates: list[Candidate],
    cases: list[TestCase],
    disagreements: list[Disagreement],
    suggestions: list[dict[str, object]],
) -> dict[str, Any]:
    stable_examples = _stable_examples(candidates, cases)
    ambiguous_counter = Counter(feature for item in disagreements for feature in item.features)
    underspecified = sorted(
        feature
        for feature, count in ambiguous_counter.items()
        if count > 0 and not _feature_is_covered(spec, feature) and feature != "literal baseline"
    )

    return {
        "tool": "ensemble-speccheck",
        "spec": {
            "path": str(spec.path),
            "title": spec.title,
            "domain": spec.domain,
            "declared_terms": sorted(spec.declared_terms),
        },
        "confidence_summary": _confidence_summary(candidates, cases, disagreements),
        "stable_behaviors": stable_examples,
        "ambiguous_behaviors": [
            {"feature": feature, "disagreement_count": count}
            for feature, count in ambiguous_counter.most_common()
        ],
        "minimal_counterexamples": [_counterexample_dict(item) for item in disagreements],
        "suggested_tests": suggestions,
        "underspecified_spec_terms": underspecified,
        "candidate_failure_summary": _candidate_summary(candidates, disagreements),
    }


def write_reports(report: dict[str, Any], output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "speccheck_report.json"
    md_path = output_dir / "speccheck_report.md"
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    md_path.write_text(_markdown_report(report), encoding="utf-8")
    return json_path, md_path


def _stable_examples(candidates: list[Candidate], cases: list[TestCase]) -> list[dict[str, object]]:
    stable: list[dict[str, object]] = []
    for case in cases:
        results = evaluate_case(candidates, case)
        groups = group_outputs(results)
        if len(groups) == 1:
            stable.append(
                {
                    "pattern": case.pattern,
                    "input": case.text,
                    "outcome": next(iter(groups)),
                    "source": case.source,
                }
            )
        if len(stable) >= 12:
            break
    return stable


def _feature_is_covered(spec: Spec, feature: str) -> bool:
    if feature in spec.declared_terms:
        return True
    return feature == "substring matching" and "full-string matching" in spec.declared_terms


def _confidence_summary(
    candidates: list[Candidate],
    cases: list[TestCase],
    disagreements: list[Disagreement],
) -> dict[str, object]:
    candidate_disagreements = sum(1 for item in disagreements if item.has_candidate_disagreement())
    expected_violations = sum(1 for item in disagreements if item.expected_mismatches)
    stable_count = len(cases) - candidate_disagreements
    agreement_rate = stable_count / len(cases) if cases else 1.0
    if agreement_rate >= 0.9 and expected_violations == 0:
        label = "high"
    elif agreement_rate >= 0.75:
        label = "medium"
    else:
        label = "low"
    return {
        "candidate_count": len(candidates),
        "case_count": len(cases),
        "stable_case_count": stable_count,
        "disagreement_count": candidate_disagreements,
        "seed_expected_violation_count": expected_violations,
        "agreement_rate": round(agreement_rate, 3),
        "confidence": label,
    }


def _counterexample_dict(disagreement: Disagreement) -> dict[str, object]:
    return {
        "pattern": disagreement.case.pattern,
        "input": disagreement.case.text,
        "source": disagreement.case.source,
        "expected": disagreement.case.expected,
        "features": disagreement.features,
        "outputs": {outcome: names for outcome, names in disagreement.output_groups.items()},
        "expected_mismatches": disagreement.expected_mismatches,
    }


def _candidate_summary(candidates: list[Candidate], disagreements: list[Disagreement]) -> list[dict[str, object]]:
    majority_misses: Counter[str] = Counter()
    expected_misses: Counter[str] = Counter()
    errors: Counter[str] = Counter()
    classes: dict[str, str] = {candidate.name: candidate.implementation_class for candidate in candidates}

    for disagreement in disagreements:
        if disagreement.has_candidate_disagreement():
            majority = majority_outcome(disagreement.output_groups)
            for outcome, names in disagreement.output_groups.items():
                if outcome != majority:
                    majority_misses.update(names)
        expected_misses.update(disagreement.expected_mismatches)
        for name, result in disagreement.results.items():
            if result.error:
                errors[name] += 1

    rows: list[dict[str, object]] = []
    for candidate in candidates:
        rows.append(
            {
                "candidate": candidate.name,
                "implementation_class": classes[candidate.name],
                "minority_output_count": majority_misses[candidate.name],
                "seed_expected_mismatch_count": expected_misses[candidate.name],
                "error_count": errors[candidate.name],
            }
        )
    return sorted(
        rows,
        key=lambda row: (
            row["seed_expected_mismatch_count"],
            row["minority_output_count"],
            row["error_count"],
        ),
        reverse=True,
    )


def _markdown_report(report: dict[str, Any]) -> str:
    lines: list[str] = []
    summary = report["confidence_summary"]
    lines.append(f"# SpecCheck Report: {report['spec']['title']}")
    lines.append("")
    lines.append("## Confidence Summary")
    lines.append(
        f"- Confidence: {summary['confidence']} ({summary['stable_case_count']}/{summary['case_count']} stable cases, "
        f"{summary['disagreement_count']} disagreement cases)"
    )
    lines.append(f"- Seed expected-result violations: {summary['seed_expected_violation_count']}")
    lines.append("")

    lines.append("## 1. Which behaviors appear stable?")
    for item in report["stable_behaviors"][:8]:
        lines.append(f"- `{item['pattern']}` against `{_escape_input(item['input'])}` -> `{item['outcome']}`")
    if not report["stable_behaviors"]:
        lines.append("- No stable behavior found in this run.")
    lines.append("")

    lines.append("## 2. Which behaviors appear ambiguous?")
    for item in report["ambiguous_behaviors"][:10]:
        lines.append(f"- {item['feature']}: {item['disagreement_count']} disagreement(s)")
    if not report["ambiguous_behaviors"]:
        lines.append("- No ambiguity regions found.")
    lines.append("")

    lines.append("## 3. What minimal examples caused disagreement?")
    for item in report["minimal_counterexamples"][:10]:
        outputs = "; ".join(f"{outcome}={','.join(names)}" for outcome, names in item["outputs"].items())
        lines.append(f"- Pattern `{item['pattern']}`, input `{_escape_input(item['input'])}`: {outputs}")
    if not report["minimal_counterexamples"]:
        lines.append("- No counterexamples found.")
    lines.append("")

    lines.append("## 4. What tests should we add?")
    for item in report["suggested_tests"][:10]:
        if item["kind"] == "regression":
            lines.append(
                f"- Add `{item['pattern']}` against `{_escape_input(item['input'])}` expecting `{item['suggested_expected']}`. "
                f"{item['reason']}"
            )
        else:
            lines.append(f"- Clarify {item['feature']}: {item['suggestion']}")
    if not report["suggested_tests"]:
        lines.append("- No new tests suggested.")
    lines.append("")

    lines.append("## 5. Which parts of the spec appear underspecified?")
    for term in report["underspecified_spec_terms"]:
        lines.append(f"- {term}")
    if not report["underspecified_spec_terms"]:
        lines.append("- No underspecified terms detected from the current disagreement set.")
    lines.append("")

    lines.append("## 6. Which implementation classes failed most often?")
    for item in report["candidate_failure_summary"]:
        lines.append(
            f"- {item['implementation_class']} (`{item['candidate']}`): "
            f"{item['seed_expected_mismatch_count']} seed mismatch(es), "
            f"{item['minority_output_count']} minority output(s), "
            f"{item['error_count']} error(s)"
        )
    lines.append("")
    return "\n".join(lines)


def _escape_input(value: str) -> str:
    return value.encode("unicode_escape").decode("ascii")
