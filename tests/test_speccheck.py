import json
import tempfile
import unittest
from pathlib import Path

from speccheck.candidates import build_candidate_ensemble
from speccheck.disagreements import dedupe_disagreements, find_disagreements
from speccheck.fuzz import generate_regex_cases
from speccheck.minimize import minimize_disagreement
from speccheck.oracle import load_seed_tests, load_spec
from speccheck.reports import build_report, write_reports
from speccheck.suggestions import suggest_tests
from speccheck.models import TestCase


class SpecCheckTests(unittest.TestCase):
    def test_seed_tests_load_expected_boolean_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            seed_path = Path(tmp) / "seeds.json"
            seed_path.write_text(
                json.dumps(
                    [
                        {"pattern": "a+", "input": "aaa", "expected": True},
                        {"pattern": "a+", "input": "b", "expected": False},
                    ]
                ),
                encoding="utf-8",
            )

            cases = load_seed_tests(seed_path)

        self.assertEqual(len(cases), 2)
        self.assertEqual(cases[0].pattern, "a+")
        self.assertEqual(cases[0].text, "aaa")
        self.assertTrue(cases[0].expected)

    def test_fuzzer_includes_edge_cases_from_regex_spec(self):
        spec = load_spec(Path("examples/regex_spec.md"))

        cases = generate_regex_cases(spec, seed_cases=[], limit=40)
        pairs = {(case.pattern, case.text) for case in cases}

        self.assertIn(("a*", ""), pairs)
        self.assertIn(("a", "ba"), pairs)
        self.assertIn((".", ""), pairs)
        self.assertEqual(len(cases), len(pairs))

    def test_disagreements_are_found_and_minimized(self):
        spec = load_spec(Path("examples/regex_spec.md"))
        candidates = build_candidate_ensemble(spec)
        cases = generate_regex_cases(spec, seed_cases=[], limit=80)

        disagreements = find_disagreements(candidates, cases)
        minimized = minimize_disagreement(disagreements[0], candidates)

        self.assertGreater(len(disagreements), 0)
        self.assertLessEqual(
            len(minimized.case.pattern) + len(minimized.case.text),
            len(disagreements[0].case.pattern) + len(disagreements[0].case.text),
        )
        self.assertGreater(len(minimized.output_groups), 1)

    def test_minimizer_preserves_candidate_disagreement_signal(self):
        spec = load_spec(Path("examples/regex_spec.md"))
        candidates = build_candidate_ensemble(spec)
        case = TestCase(pattern="a", text="ba", expected=False, source="seed")
        disagreement = find_disagreements(candidates, [case])[0]

        minimized = minimize_disagreement(disagreement, candidates)

        self.assertGreater(len(minimized.output_groups), 1)
        self.assertGreater(len(minimized.expected_mismatches), 0)
        self.assertEqual(minimized.case.pattern, "a")
        self.assertEqual(minimized.case.text, "ba")

    def test_dedupe_disagreements_collapses_same_minimized_signal(self):
        spec = load_spec(Path("examples/regex_spec.md"))
        candidates = build_candidate_ensemble(spec)
        case = TestCase(pattern="", text="aa", source="fuzz")
        minimized = [minimize_disagreement(find_disagreements(candidates, [case])[0], candidates)]

        deduped = dedupe_disagreements([minimized[0], minimized[0]])

        self.assertEqual(len(deduped), 1)

    def test_suggestions_and_reports_answer_review_questions(self):
        spec = load_spec(Path("examples/regex_spec.md"))
        seed_cases = load_seed_tests(Path("examples/regex_seed_tests.json"))
        candidates = build_candidate_ensemble(spec)
        cases = generate_regex_cases(spec, seed_cases=seed_cases, limit=80)
        disagreements = [
            minimize_disagreement(item, candidates)
            for item in find_disagreements(candidates, cases)[:5]
        ]

        suggestions = suggest_tests(spec, disagreements)
        report = build_report(spec, candidates, cases, disagreements, suggestions)

        self.assertIn("stable_behaviors", report)
        self.assertIn("ambiguous_behaviors", report)
        self.assertIn("minimal_counterexamples", report)
        self.assertIn("suggested_tests", report)
        self.assertIn("underspecified_spec_terms", report)
        self.assertIn("candidate_failure_summary", report)
        self.assertGreater(len(report["suggested_tests"]), 0)
        self.assertNotIn("substring matching", report["underspecified_spec_terms"])

        with tempfile.TemporaryDirectory() as tmp:
            json_path, md_path = write_reports(report, Path(tmp))
            self.assertTrue(json_path.exists())
            self.assertTrue(md_path.exists())
            markdown = md_path.read_text(encoding="utf-8")

        self.assertIn("Which behaviors appear stable?", markdown)
        self.assertIn("What tests should we add?", markdown)


if __name__ == "__main__":
    unittest.main()
