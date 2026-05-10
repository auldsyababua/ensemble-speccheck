#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from speccheck.candidates import build_candidate_ensemble
from speccheck.disagreements import dedupe_disagreements, find_disagreements
from speccheck.fuzz import generate_regex_cases
from speccheck.minimize import minimize_disagreement
from speccheck.oracle import load_seed_tests, load_spec
from speccheck.reports import build_report, write_reports
from speccheck.suggestions import suggest_tests


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run deterministic implementation-ensemble checks against a plain-English spec."
    )
    parser.add_argument("--spec", required=True, type=Path, help="Path to a Markdown/plain-English spec.")
    parser.add_argument("--seed-tests", type=Path, default=None, help="Optional JSON seed tests.")
    parser.add_argument("--cases", type=int, default=160, help="Maximum generated cases to run.")
    parser.add_argument("--max-counterexamples", type=int, default=20, help="Maximum disagreements to minimize.")
    parser.add_argument("--reports-dir", type=Path, default=Path("reports"), help="Report output directory.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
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
    json_path, md_path = write_reports(report, args.reports_dir)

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


if __name__ == "__main__":
    raise SystemExit(main())
