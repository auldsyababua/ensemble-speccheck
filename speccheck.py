#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from speccheck.candidates import build_candidate_ensemble
from speccheck.disagreements import dedupe_disagreements, find_disagreements
from speccheck.fuzz import generate_regex_cases
from speccheck.function_workflow import run_function_workflow
from speccheck.minimize import minimize_disagreement
from speccheck.oracle import load_seed_tests, load_spec
from speccheck.reports import build_report, write_reports
from speccheck.suggestions import suggest_tests


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run deterministic implementation-ensemble checks against specs or Python functions."
    )
    parser.add_argument("--target", default=None, help="Python function target as path/to/file.py::function_name.")
    parser.add_argument(
        "--mode",
        choices=("implementation_only", "spec_plus_implementation", "tests_only"),
        default=None,
        help="Source-of-truth mode for Python function targets.",
    )
    parser.add_argument("--spec", type=Path, default=None, help="Path to a Markdown/plain-English spec.")
    parser.add_argument("--tests", type=Path, default=None, help="Optional JSON function tests.")
    parser.add_argument("--seed-tests", type=Path, default=None, help="Legacy regex seed tests JSON.")
    parser.add_argument("--seed", type=int, default=0, help="Deterministic generation seed.")
    parser.add_argument("--cases", type=int, default=160, help="Maximum generated cases to run.")
    parser.add_argument("--max-candidates", type=int, default=18, help="Maximum candidates to compare.")
    parser.add_argument("--max-counterexamples", type=int, default=20, help="Maximum disagreements to minimize.")
    parser.add_argument(
        "--report-dir",
        "--reports-dir",
        dest="report_dir",
        type=Path,
        default=Path("reports"),
        help="Report output directory.",
    )
    parser.add_argument("--json", action="store_true", help="Print a machine-readable summary.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.target:
        mode = args.mode or ("spec_plus_implementation" if args.spec else "implementation_only")
        report = run_function_workflow(
            target_ref=args.target,
            mode=mode,
            spec_path=args.spec,
            tests_path=args.tests,
            seed=args.seed,
            max_candidates=args.max_candidates,
            case_limit=args.cases,
            report_dir=args.report_dir,
        )
        if args.json:
            print(json.dumps(_json_summary(report), sort_keys=True))
        else:
            _print_function_summary(report)
        return 0

    if args.spec is None:
        raise SystemExit("--spec is required unless --target is provided")

    seed_path = args.seed_tests or _default_seed_path(args.spec)
    spec = load_spec(args.spec)
    seed_cases = load_seed_tests(seed_path)
    candidates = build_candidate_ensemble(spec)
    cases = generate_regex_cases(spec, seed_cases=seed_cases, limit=args.cases)

    raw_disagreements = find_disagreements(candidates, cases)
    minimized = dedupe_disagreements(
        [
            minimize_disagreement(disagreement, candidates)
            for disagreement in raw_disagreements[: args.max_counterexamples]
        ]
    )
    suggestions = suggest_tests(spec, minimized)
    report = build_report(spec, candidates, cases, minimized, suggestions)
    json_path, md_path = write_reports(report, args.report_dir)

    if args.json:
        print(
            json.dumps(
                {
                    "workflow": "regex_spec",
                    "spec": str(args.spec),
                    "case_count": report["confidence_summary"]["case_count"],
                    "disagreement_count": report["confidence_summary"]["disagreement_count"],
                    "report_dir": str(args.report_dir),
                },
                sort_keys=True,
            )
        )
    else:
        _print_summary(report, json_path, md_path)
    return 0


def _default_seed_path(spec_path: Path) -> Path | None:
    candidate = spec_path.with_name(spec_path.stem.replace("_spec", "_seed_tests") + ".json")
    return candidate if candidate.exists() else None


def _print_summary(report: dict[str, object], json_path: Path, md_path: Path) -> None:
    summary = report["confidence_summary"]
    print("ensemble-speccheck")
    print(f"Spec: {report['spec']['path']}")
    print(
        "Summary: "
        f"{summary['stable_case_count']}/{summary['case_count']} stable cases, "
        f"{summary['disagreement_count']} disagreement cases, "
        f"confidence={summary['confidence']}"
    )
    print(f"Reports: {md_path} and {json_path}")

    counterexamples = report["minimal_counterexamples"]
    if counterexamples:
        print("Top minimized counterexamples:")
        for item in counterexamples[:5]:
            escaped_input = item["input"].encode("unicode_escape").decode("ascii")
            outputs = "; ".join(f"{outcome}={','.join(names)}" for outcome, names in item["outputs"].items())
            print(f"- pattern={item['pattern']!r} input={escaped_input!r} -> {outputs}")
    else:
        print("No disagreements found.")


def _print_function_summary(report: dict[str, object]) -> None:
    summary = report["confidence_summary"]
    exports = report["exports"]
    print("ensemble-speccheck")
    print(f"Target: {report['target']['signature']}")
    print(f"Mode: {report['mode']}")
    print(
        "Summary: "
        f"{summary['stable_case_count']}/{summary['case_count']} stable cases, "
        f"{summary['disagreement_count']} disagreement cases, "
        f"{summary['expected_violation_count']} expected-result violations, "
        f"confidence={summary['confidence']}"
    )
    print(f"Reports: {exports['markdown']} and {exports['json']}")
    print(f"Exports: {exports['pytest']} and {exports['corpus']}")

    suggestions = report["suggested_tests"]
    if suggestions:
        print("Top suggested tests:")
        for item in suggestions[:5]:
            print(f"- {item['title']} [{item['confidence_label']} {item['confidence_score']}]")
            print(f"  {item['disagreement_trigger']}")
    else:
        print("No disagreements found.")


def _json_summary(report: dict[str, object]) -> dict[str, object]:
    summary = report["confidence_summary"]
    return {
        "workflow": report["workflow"],
        "mode": report["mode"],
        "target": report["target"]["name"],
        "case_count": summary["case_count"],
        "disagreement_count": summary["disagreement_count"],
        "expected_violation_count": summary["expected_violation_count"],
        "confidence": summary["confidence"],
        "report_dir": str(Path(report["exports"]["json"]).parent),
    }


if __name__ == "__main__":
    raise SystemExit(main())
