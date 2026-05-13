# Real-World Python Targeting Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add deterministic Python function targeting, practical report output, real-world examples, and regression exports.

**Architecture:** Preserve the legacy regex path and add a parallel function path behind `--target`. The function path owns import/signature handling, case loading/generation, candidate mutation, scoring, and export generation.

**Tech Stack:** Python standard library, `unittest`, deterministic local file imports, AST transforms.

**Verification:** `python3 -m unittest discover -s tests`, targeted CLI runs for each example, and generated report/export inspection.

---

### Task 1: Public Function Workflow Tests

**Files:**
- Create: `tests/test_python_workflow.py`

**Invariant:** A developer can point the tool at `file.py::function`, load JSON tests, run the function workflow, and receive structured reports plus export artifacts.

**Proof:** `python3 -m unittest tests/test_python_workflow.py` fails before implementation because the new modules do not exist, then passes after implementation.

### Task 2: Target Import And Test Loading

**Files:**
- Create: `speccheck/targets.py`
- Modify: `speccheck/models.py`

**Invariant:** Target references import deterministically from local paths, expose signature metadata, and load JSON test cases with `args`, `kwargs`, `expected`, `expected_error`, `name`, and `reason`.

**Proof:** Target import and loader tests pass.

### Task 3: Case Generation And Candidate Ensemble

**Files:**
- Create: `speccheck/function_fuzz.py`
- Create: `speccheck/function_candidates.py`

**Invariant:** Function cases are generated from signatures and domain hints, and candidate variants include AST-level and semantic perturbations while staying deterministic and standard-library only.

**Proof:** Workflow tests produce at least one useful disagreement against a realistic string utility.

### Task 4: Disagreement Mining, Scoring, And Reports

**Files:**
- Create: `speccheck/function_workflow.py`
- Create: `speccheck/function_reports.py`
- Modify: `speccheck.py`

**Invariant:** All modes run through a stable pipeline, report confidence labels, include ambiguity analysis, and export Markdown, JSON, pytest, and JSON corpus files.

**Proof:** CLI tests pass and generated files exist.

### Task 5: Real-World Examples And Evaluation

**Files:**
- Create: `examples/realworld/*.py`
- Create: `examples/realworld/*_spec.md`
- Create: `examples/realworld/*_tests.json`
- Create: `REAL_WORLD_EVALUATION.md`
- Modify: `README.md`

**Invariant:** At least five realistic examples run locally and document observed signal quality.

**Proof:** Run `speccheck.py` against the examples and record the findings.

### Task 6: Final Verification And Commit

**Files:**
- All touched files.

**Invariant:** Tests pass, CLI examples run, reports are generated, and changes are committed cleanly.

**Proof:** `python3 -m unittest discover -s tests`, selected CLI runs, `git status --short`, and a final `git commit`.
