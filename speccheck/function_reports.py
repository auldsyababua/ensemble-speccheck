from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from .models import (
    FunctionCandidate,
    FunctionCandidateResult,
    FunctionCase,
    FunctionDisagreement,
    FunctionTarget,
    Spec,
    stable_repr,
)


def build_function_report(
    target: FunctionTarget,
    spec: Spec | None,
    mode: str,
    candidates: list[FunctionCandidate],
    cases: list[FunctionCase],
    disagreements: list[FunctionDisagreement],
    tests_path: Path | None,
    seed: int,
) -> dict[str, Any]:
    suggestions = _suggest_tests(target, disagreements)
    return {
        "tool": "ensemble-speccheck",
        "workflow": "python_function",
        "mode": mode,
        "seed": seed,
        "target": {
            "ref": target.ref,
            "path": str(target.module_path),
            "name": target.name,
            "signature": target.signature_text,
            "docstring": target.docstring,
        },
        "spec": _spec_dict(spec),
        "tests_path": str(tests_path) if tests_path else None,
        "confidence_summary": _confidence_summary(candidates, cases, disagreements),
        "ambiguity_analysis": _ambiguity_analysis(disagreements),
        "minimal_counterexamples": [_counterexample_dict(item) for item in disagreements],
        "suggested_tests": suggestions,
        "candidate_failure_summary": _candidate_summary(candidates, disagreements),
        "stable_behaviors": _stable_behaviors(cases, disagreements),
    }


def write_function_reports(report: dict[str, Any], output_dir: Path) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "json": output_dir / "speccheck_report.json",
        "markdown": output_dir / "speccheck_report.md",
        "pytest": output_dir / "generated_regression_tests.py",
        "corpus": output_dir / "regression_corpus.json",
    }
    safe_report = json_safe(report)
    paths["json"].write_text(json.dumps(safe_report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    paths["markdown"].write_text(_markdown_report(safe_report), encoding="utf-8")
    paths["pytest"].write_text(_pytest_export(safe_report), encoding="utf-8")
    paths["corpus"].write_text(json.dumps(_corpus_export(safe_report), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return paths


def json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): json_safe(inner) for key, inner in value.items()}
    if isinstance(value, tuple):
        return [json_safe(inner) for inner in value]
    if isinstance(value, list):
        return [json_safe(inner) for inner in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if hasattr(value, "isoformat") and callable(value.isoformat):
        return {"type": type(value).__name__, "isoformat": value.isoformat()}
    return repr(value)


def _spec_dict(spec: Spec | None) -> dict[str, Any] | None:
    if spec is None:
        return None
    return {
        "path": str(spec.path),
        "title": spec.title,
        "domain": spec.domain,
        "declared_terms": sorted(spec.declared_terms),
    }


def _confidence_summary(
    candidates: list[FunctionCandidate],
    cases: list[FunctionCase],
    disagreements: list[FunctionDisagreement],
) -> dict[str, Any]:
    by_type = Counter(item.finding_type for item in disagreements)
    expected_violations = sum(1 for item in disagreements if "target_implementation" in item.expected_mismatches)
    candidate_expected_mismatches = sum(
        1 for item in disagreements if item.expected_mismatches and "target_implementation" not in item.expected_mismatches
    )
    high_confidence = sum(1 for item in disagreements if item.confidence_score >= 0.75)
    stable_count = max(0, len(cases) - len(disagreements))
    if expected_violations:
        label = "attention-needed"
    elif high_confidence:
        label = "medium"
    elif disagreements:
        label = "exploratory"
    else:
        label = "quiet"
    return {
        "candidate_count": len(candidates),
        "case_count": len(cases),
        "stable_case_count": stable_count,
        "disagreement_count": len(disagreements),
        "expected_violation_count": expected_violations,
        "candidate_expected_mismatch_count": candidate_expected_mismatches,
        "high_confidence_count": high_confidence,
        "finding_counts": dict(sorted(by_type.items())),
        "confidence": label,
    }


def _ambiguity_analysis(disagreements: list[FunctionDisagreement]) -> list[dict[str, Any]]:
    counts = Counter(feature for item in disagreements for feature in item.features)
    rows: list[dict[str, Any]] = []
    for feature, count in counts.most_common(12):
        related = [item for item in disagreements if feature in item.features]
        max_score = max((item.confidence_score for item in related), default=0.0)
        rows.append(
            {
                "feature": feature,
                "message": _ambiguity_message(feature),
                "disagreement_count": count,
                "confidence_score": round(max_score, 2),
                "example": _case_call(related[0].case) if related else "",
            }
        )
    return rows


def _suggest_tests(
    target: FunctionTarget,
    disagreements: list[FunctionDisagreement],
) -> list[dict[str, Any]]:
    suggestions: list[dict[str, Any]] = []
    feature_counts: Counter[str] = Counter()
    for index, disagreement in enumerate(disagreements[:12], start=1):
        if disagreement.case.source == "tests" and "target_implementation" not in disagreement.expected_mismatches:
            continue
        if disagreement.confidence_score < 0.55 and "target_implementation" not in disagreement.expected_mismatches:
            continue
        primary_feature = disagreement.features[0] if disagreement.features else "baseline behavior"
        if feature_counts[primary_feature] >= 3:
            continue
        target_result = disagreement.results.get("target_implementation")
        expected_repr = _expected_repr(disagreement.case, target_result)
        suggestion = {
            "kind": "regression",
            "title": _suggestion_title(target, disagreement),
            "test_name": f"test_speccheck_{_slug(disagreement.case.name)}_{index}",
            "args": list(disagreement.case.args),
            "kwargs": disagreement.case.kwargs,
            "expected": json_safe(disagreement.case.expected) if disagreement.case.has_expected else json_safe(target_result.value if target_result else None),
            "expected_repr": expected_repr,
            "expected_error": disagreement.case.expected_error or (target_result.error_type if target_result and target_result.error_type else None),
            "why_it_matters": _why_it_matters(disagreement),
            "disagreement_trigger": _trigger_text(disagreement),
            "likely_failure_modes": _likely_failure_modes(disagreement),
            "confidence_score": disagreement.confidence_score,
            "confidence_label": disagreement.confidence_label,
            "finding_type": disagreement.finding_type,
            "minimal_reproduction": _minimal_reproduction(target, disagreement),
            "candidate_outputs": {
                outcome: names for outcome, names in disagreement.output_groups.items()
            },
            "source": disagreement.case.source,
            "reason": disagreement.case.reason,
        }
        suggestions.append(suggestion)
        feature_counts[primary_feature] += 1
    return suggestions


def _counterexample_dict(disagreement: FunctionDisagreement) -> dict[str, Any]:
    return {
        "case": {
            "name": disagreement.case.name,
            "args": list(disagreement.case.args),
            "kwargs": disagreement.case.kwargs,
            "source": disagreement.case.source,
            "reason": disagreement.case.reason,
        },
        "features": disagreement.features,
        "outputs": {outcome: names for outcome, names in disagreement.output_groups.items()},
        "expected_mismatches": disagreement.expected_mismatches,
        "confidence_score": disagreement.confidence_score,
        "confidence_label": disagreement.confidence_label,
        "finding_type": disagreement.finding_type,
    }


def _candidate_summary(
    candidates: list[FunctionCandidate],
    disagreements: list[FunctionDisagreement],
) -> list[dict[str, Any]]:
    expected_misses: Counter[str] = Counter()
    minority_outputs: Counter[str] = Counter()
    errors: Counter[str] = Counter()
    classes = {candidate.name: candidate.implementation_class for candidate in candidates}
    descriptions = {candidate.name: candidate.description for candidate in candidates}
    for disagreement in disagreements:
        expected_misses.update(disagreement.expected_mismatches)
        majority = _majority_outcome(disagreement.output_groups)
        for outcome, names in disagreement.output_groups.items():
            if outcome != majority:
                minority_outputs.update(names)
        for name, result in disagreement.results.items():
            if result.error_type:
                errors[name] += 1

    return [
        {
            "candidate": candidate.name,
            "implementation_class": classes[candidate.name],
            "description": descriptions[candidate.name],
            "minority_output_count": minority_outputs[candidate.name],
            "expected_mismatch_count": expected_misses[candidate.name],
            "error_count": errors[candidate.name],
        }
        for candidate in sorted(
            candidates,
            key=lambda item: (
                expected_misses[item.name],
                minority_outputs[item.name],
                errors[item.name],
            ),
            reverse=True,
        )
    ]


def _stable_behaviors(
    cases: list[FunctionCase],
    disagreements: list[FunctionDisagreement],
) -> list[dict[str, Any]]:
    disagreement_keys = {item.case.key() for item in disagreements}
    rows: list[dict[str, Any]] = []
    for case in cases:
        if case.key() not in disagreement_keys:
            rows.append(
                {
                    "case": case.name,
                    "args": list(case.args),
                    "kwargs": case.kwargs,
                    "source": case.source,
                    "reason": case.reason,
                }
            )
        if len(rows) >= 12:
            break
    return rows


def _markdown_report(report: dict[str, Any]) -> str:
    summary = report["confidence_summary"]
    lines = [
        f"# SpecCheck Report: {report['target']['name']}",
        "",
        "## Summary",
        f"- Mode: `{report['mode']}`",
        f"- Target: `{report['target']['signature']}`",
        f"- Cases: {summary['case_count']} checked, {summary['disagreement_count']} disagreement(s), {summary['expected_violation_count']} expected-result violation(s)",
        f"- Confidence: {summary['confidence']} ({summary['high_confidence_count']} high-confidence finding(s))",
        "",
        "## Ambiguity Analysis",
    ]
    if report["ambiguity_analysis"]:
        for item in report["ambiguity_analysis"]:
            lines.append(
                f"- **{item['feature']}** ({item['disagreement_count']}): {item['message']} Example: `{item['example']}`"
            )
    else:
        lines.append("- No ambiguity regions detected in this run.")

    lines.extend(["", "## Suggested Tests"])
    if report["suggested_tests"]:
        for item in report["suggested_tests"]:
            lines.extend(
                [
                    f"### {item['title']}",
                    f"- Confidence: {item['confidence_label']} ({item['confidence_score']})",
                    f"- Why it matters: {item['why_it_matters']}",
                    f"- Trigger: {item['disagreement_trigger']}",
                    f"- Likely failure modes: {', '.join(item['likely_failure_modes'])}",
                    "",
                    "```python",
                    item["minimal_reproduction"],
                    "```",
                    "",
                ]
            )
    else:
        lines.append("- No regression tests suggested.")

    lines.extend(["", "## Minimal Counterexamples"])
    for item in report["minimal_counterexamples"][:12]:
        outputs = "; ".join(f"{outcome}={','.join(names)}" for outcome, names in item["outputs"].items())
        lines.append(f"- `{_case_call_dict(item['case'])}` -> {outputs} [{item['confidence_label']}]")
    if not report["minimal_counterexamples"]:
        lines.append("- None.")

    lines.extend(["", "## Candidate Signal"])
    for item in report["candidate_failure_summary"]:
        lines.append(
            f"- `{item['candidate']}` ({item['implementation_class']}): "
            f"{item['expected_mismatch_count']} expected mismatch(es), "
            f"{item['minority_output_count']} minority output(s), "
            f"{item['error_count']} error(s)"
        )
    lines.append("")
    return "\n".join(lines)


def _pytest_export(report: dict[str, Any]) -> str:
    target_path = report["target"]["path"]
    target_name = report["target"]["name"].split(".")[-1]
    lines = [
        "# Generated by ensemble-speccheck. Review expected behavior before committing.",
        "from __future__ import annotations",
        "",
        "import importlib.util",
        "from pathlib import Path",
        "",
        f"MODULE_PATH = Path({target_path!r})",
        f"TARGET_NAME = {target_name!r}",
        "",
        "",
        "def _load_target():",
        "    spec = importlib.util.spec_from_file_location('speccheck_generated_target', MODULE_PATH)",
        "    module = importlib.util.module_from_spec(spec)",
        "    assert spec is not None and spec.loader is not None",
        "    spec.loader.exec_module(module)",
        "    return getattr(module, TARGET_NAME)",
        "",
        "",
        "def _stable_value(value):",
        "    if isinstance(value, dict):",
        "        return {str(k): _stable_value(v) for k, v in sorted(value.items(), key=lambda item: repr(item[0]))}",
        "    if isinstance(value, tuple):",
        "        return {'__tuple__': [_stable_value(v) for v in value]}",
        "    if isinstance(value, list):",
        "        return [_stable_value(v) for v in value]",
        "    if isinstance(value, set):",
        "        return {'__set__': sorted((_stable_value(v) for v in value), key=repr)}",
        "    if hasattr(value, 'isoformat') and callable(value.isoformat):",
        "        return {'__type__': type(value).__name__, 'isoformat': value.isoformat()}",
        "    if isinstance(value, (str, int, float, bool)) or value is None:",
        "        return value",
        "    return {'__type__': type(value).__name__, 'repr': repr(value)}",
        "",
        "",
    ]
    for item in report["suggested_tests"]:
        test_name = _safe_identifier(item["test_name"])
        lines.extend(
            [
                f"def {test_name}():",
                "    target = _load_target()",
                f"    args = {item['args']!r}",
                f"    kwargs = {item['kwargs']!r}",
            ]
        )
        if item.get("expected_error"):
            expected_error = item["expected_error"]
            lines.extend(
                [
                    "    try:",
                    "        target(*args, **kwargs)",
                    f"    except {expected_error}:",
                    "        return",
                    f"    raise AssertionError('expected {expected_error}')",
                    "",
                ]
            )
        else:
            lines.extend(
                [
                    "    result = target(*args, **kwargs)",
                    f"    assert repr(_stable_value(result)) == {item['expected_repr']!r}",
                    "",
                ]
            )
    if not report["suggested_tests"]:
        lines.extend(["def test_speccheck_no_suggestions():", "    assert True", ""])
    return "\n".join(lines)


def _corpus_export(report: dict[str, Any]) -> dict[str, Any]:
    return {
        "target": report["target"],
        "mode": report["mode"],
        "tests": [
            {
                "name": item["test_name"],
                "args": item["args"],
                "kwargs": item["kwargs"],
                "expected": item["expected"],
                "expected_repr": item["expected_repr"],
                "expected_error": item["expected_error"],
                "why": item["why_it_matters"],
                "confidence_score": item["confidence_score"],
                "confidence_label": item["confidence_label"],
            }
            for item in report["suggested_tests"]
        ],
    }


def _expected_repr(case: FunctionCase, target_result: FunctionCandidateResult | None) -> str:
    if case.has_expected:
        return stable_repr(case.expected)
    if target_result is None or target_result.error_type:
        return "None"
    return stable_repr(target_result.value)


def _suggestion_title(target: FunctionTarget, disagreement: FunctionDisagreement) -> str:
    feature = disagreement.features[0] if disagreement.features else "edge case"
    return f"Add regression for {target.name} {feature}"


def _why_it_matters(disagreement: FunctionDisagreement) -> str:
    feature = disagreement.features[0] if disagreement.features else "this edge case"
    if disagreement.expected_mismatches:
        if "target_implementation" in disagreement.expected_mismatches:
            return "The target implementation contradicts provided expected behavior."
        return f"Provided tests define this behavior, but {len(disagreement.expected_mismatches)} candidate(s) disagree."
    return f"{feature} produced different plausible outputs, which is exactly where regressions and review confusion tend to hide."


def _trigger_text(disagreement: FunctionDisagreement) -> str:
    groups = []
    for outcome, names in disagreement.output_groups.items():
        groups.append(f"{','.join(names)} -> {outcome}")
    return f"{_case_call(disagreement.case)} split candidates: " + "; ".join(groups)


def _likely_failure_modes(disagreement: FunctionDisagreement) -> list[str]:
    modes: list[str] = []
    for feature in disagreement.features:
        if "None" in feature:
            modes.append("silent None coercion vs explicit rejection")
        elif "whitespace" in feature:
            modes.append("unexpected trimming or preserved padding")
        elif "Unicode" in feature:
            modes.append("ASCII-only assumptions")
        elif "separator" in feature:
            modes.append("collapsed vs preserved separators")
        elif "querystring" in feature:
            modes.append("first-value vs multi-value parsing")
        elif "date-only" in feature:
            modes.append("midnight default and timezone attachment")
        elif "timezone" in feature:
            modes.append("naive vs timezone-aware values")
        elif "numeric" in feature:
            modes.append("off-by-one boundary behavior")
        elif "exception" in feature:
            modes.append("exception type drift")
    return modes or ["underspecified edge-case semantics"]


def _minimal_reproduction(target: FunctionTarget, disagreement: FunctionDisagreement) -> str:
    target_result = disagreement.results.get("target_implementation")
    args = list(disagreement.case.args)
    kwargs = disagreement.case.kwargs
    if target_result and target_result.error_type:
        expected = f"# raises {target_result.error_type}"
    else:
        expected = stable_repr(target_result.value if target_result else None)
    return "\n".join(
        [
            f"from {target.module_path.stem} import {target.name.split('.')[-1]}",
            "",
            f"result = {target.name.split('.')[-1]}(*{args!r}, **{kwargs!r})",
            f"assert repr(result) == {expected!r}",
        ]
    )


def _majority_outcome(groups: dict[str, list[str]]) -> str:
    counts = Counter({outcome: len(names) for outcome, names in groups.items()})
    return counts.most_common(1)[0][0]


def _case_call(case: FunctionCase) -> str:
    return f"args={list(case.args)!r}, kwargs={case.kwargs!r}"


def _case_call_dict(case: dict[str, Any]) -> str:
    return f"args={case['args']!r}, kwargs={case['kwargs']!r}"


def _ambiguity_message(feature: str) -> str:
    messages = {
        "repeated or platform separators": "Behavior around repeated slashes or platform separators appears underspecified.",
        "timezone handling": "Timezone handling differs across plausible implementations.",
        "date-only parsing semantics": "Date-only input semantics differ from datetime input semantics and need an explicit contract.",
        "whitespace normalization": "Trailing or surrounding whitespace semantics appear inconsistent.",
        "None/null handling": "None/null handling is not pinned down by tests or spec text.",
        "querystring parsing semantics": "Repeated keys, blank values, and percent-decoding need explicit querystring semantics.",
        "URL parsing semantics": "URL normalization choices such as scheme, host casing, and missing schemes need clarification.",
        "deduplication behavior": "Ordering and duplicate preservation differ across plausible outputs.",
        "numeric boundary condition": "Boundary conditions around zero, one, or negative values need direct tests.",
    }
    return messages.get(feature, f"Behavior around {feature} appears underspecified.")


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_]+", "_", value.strip().lower()).strip("_")
    return slug or "case"


def _safe_identifier(value: str) -> str:
    value = _slug(value)
    if not value.startswith("test_"):
        value = f"test_{value}"
    return value
