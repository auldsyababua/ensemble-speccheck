import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

from speccheck.function_workflow import run_function_workflow
from speccheck.targets import import_function_target, load_function_tests


class PythonFunctionWorkflowTests(unittest.TestCase):
    def test_import_function_target_extracts_signature(self):
        with tempfile.TemporaryDirectory() as tmp:
            module_path = Path(tmp) / "sample_target.py"
            module_path.write_text(
                textwrap.dedent(
                    """
                    def normalize_path(path: str | None, keep_trailing: bool = False) -> str:
                        return "" if path is None else path.strip("/")
                    """
                ),
                encoding="utf-8",
            )

            target = import_function_target(f"{module_path}::normalize_path")

        self.assertEqual(target.name, "normalize_path")
        self.assertEqual(target.module_path.name, "sample_target.py")
        self.assertIn("path: str | None", target.signature_text)
        self.assertIn("keep_trailing: bool = False", target.signature_text)

    def test_load_function_tests_accepts_args_kwargs_and_expected_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            tests_path = Path(tmp) / "cases.json"
            tests_path.write_text(
                json.dumps(
                    {
                        "tests": [
                            {
                                "name": "normalizes repeated slash",
                                "args": ["a//b"],
                                "kwargs": {"keep_trailing": False},
                                "expected": "a/b",
                                "reason": "Repeated separators are common in joined paths.",
                            },
                            {
                                "name": "rejects none",
                                "args": [None],
                                "expected_error": "TypeError",
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )

            cases = load_function_tests(tests_path)

        self.assertEqual(len(cases), 2)
        self.assertEqual(cases[0].args, ("a//b",))
        self.assertEqual(cases[0].kwargs, {"keep_trailing": False})
        self.assertEqual(cases[0].expected, "a/b")
        self.assertEqual(cases[1].expected_error, "TypeError")

    def test_function_workflow_writes_review_quality_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            module_path = root / "string_utils.py"
            module_path.write_text(_string_utils_source(), encoding="utf-8")
            report_dir = root / "reports"

            report = run_function_workflow(
                target_ref=f"{module_path}::normalize_path",
                mode="implementation_only",
                spec_path=None,
                tests_path=None,
                seed=7,
                max_candidates=10,
                case_limit=48,
                report_dir=report_dir,
            )

            self.assertEqual(report["target"]["name"], "normalize_path")
            self.assertEqual(report["mode"], "implementation_only")
            self.assertGreater(report["confidence_summary"]["case_count"], 0)
            self.assertGreater(len(report["suggested_tests"]), 0)
            self.assertGreater(len(report["ambiguity_analysis"]), 0)

            suggestion = report["suggested_tests"][0]
            for key in (
                "why_it_matters",
                "disagreement_trigger",
                "likely_failure_modes",
                "confidence_score",
                "minimal_reproduction",
            ):
                self.assertIn(key, suggestion)

            self.assertTrue((report_dir / "speccheck_report.json").exists())
            self.assertTrue((report_dir / "speccheck_report.md").exists())
            self.assertTrue((report_dir / "generated_regression_tests.py").exists())
            self.assertTrue((report_dir / "regression_corpus.json").exists())
            pytest_export = (report_dir / "generated_regression_tests.py").read_text(encoding="utf-8")
            self.assertIn("def test_", pytest_export)
            self.assertIn("normalize_path", pytest_export)

    def test_cli_target_tests_only_json_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            module_path = root / "string_utils.py"
            module_path.write_text(_string_utils_source(), encoding="utf-8")
            tests_path = root / "cases.json"
            tests_path.write_text(
                json.dumps(
                    [
                        {"name": "empty", "args": [""], "expected": ""},
                        {"name": "absolute", "args": ["/a//b"], "expected": "/a/b"},
                    ]
                ),
                encoding="utf-8",
            )
            report_dir = root / "reports"

            completed = subprocess.run(
                [
                    sys.executable,
                    "speccheck.py",
                    "--target",
                    f"{module_path}::normalize_path",
                    "--mode",
                    "tests_only",
                    "--tests",
                    str(tests_path),
                    "--seed",
                    "11",
                    "--max-candidates",
                    "6",
                    "--report-dir",
                    str(report_dir),
                    "--json",
                ],
                cwd=Path(__file__).resolve().parents[1],
                text=True,
                capture_output=True,
                check=False,
            )

        self.assertEqual(completed.returncode, 0, completed.stderr)
        summary = json.loads(completed.stdout)
        self.assertEqual(summary["mode"], "tests_only")
        self.assertEqual(summary["target"], "normalize_path")
        self.assertEqual(summary["case_count"], 2)
        self.assertIn("report_dir", summary)


def _string_utils_source() -> str:
    return textwrap.dedent(
        """
        def normalize_path(path: str | None, keep_trailing: bool = False) -> str:
            if path is None:
                return ""
            value = path.replace("\\\\", "/").strip()
            absolute = value.startswith("/")
            trailing = value.endswith("/") and keep_trailing
            parts = [part for part in value.split("/") if part and part != "."]
            normalized = "/".join(parts)
            if absolute:
                normalized = "/" + normalized
            if trailing and normalized != "/":
                normalized += "/"
            return normalized
        """
    )


if __name__ == "__main__":
    unittest.main()
