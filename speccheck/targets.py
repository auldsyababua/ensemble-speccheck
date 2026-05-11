from __future__ import annotations

import hashlib
import importlib.util
import inspect
import json
import sys
from pathlib import Path
from typing import Any

from .models import FunctionCase, FunctionTarget


def import_function_target(ref: str) -> FunctionTarget:
    if "::" not in ref:
        raise ValueError("target must use the form path/to/file.py::function_name")

    path_text, qualname = ref.split("::", 1)
    module_path = Path(path_text).expanduser().resolve()
    if not module_path.exists():
        raise FileNotFoundError(f"target module does not exist: {module_path}")
    if module_path.suffix != ".py":
        raise ValueError("target module must be a Python .py file")

    module = _load_module(module_path)
    obj: Any = module
    for part in qualname.split("."):
        if not part:
            raise ValueError(f"invalid target name in {ref!r}")
        obj = getattr(obj, part)
    if not callable(obj):
        raise TypeError(f"target {qualname!r} is not callable")

    signature = inspect.signature(obj)
    try:
        source = inspect.getsource(obj)
    except (OSError, TypeError):
        source = ""

    return FunctionTarget(
        ref=ref,
        module_path=module_path,
        name=qualname,
        function=obj,
        signature=signature,
        signature_text=f"{qualname}{signature}",
        docstring=inspect.getdoc(obj) or "",
        source=source,
    )


def load_function_tests(path: Path | None) -> list[FunctionCase]:
    if path is None or not path.exists():
        return []

    raw = json.loads(path.read_text(encoding="utf-8"))
    rows = raw.get("tests", raw) if isinstance(raw, dict) else raw
    if not isinstance(rows, list):
        raise ValueError("function tests must be a JSON list or an object with a tests list")

    cases: list[FunctionCase] = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ValueError(f"test case {index} must be an object")
        if "args" in row:
            args = row["args"]
            if not isinstance(args, list):
                raise ValueError(f"test case {index} args must be a list")
        elif "input" in row:
            args = [row["input"]]
        else:
            args = []

        kwargs = row.get("kwargs", {})
        if not isinstance(kwargs, dict):
            raise ValueError(f"test case {index} kwargs must be an object")

        has_expected = "expected" in row
        expected_error = row.get("expected_error")
        if expected_error is not None and not isinstance(expected_error, str):
            raise ValueError(f"test case {index} expected_error must be a string")

        cases.append(
            FunctionCase(
                name=str(row.get("name") or f"case_{index + 1}"),
                args=tuple(args),
                kwargs=dict(kwargs),
                expected=row.get("expected"),
                has_expected=has_expected,
                expected_error=expected_error,
                source=str(row.get("source") or "tests"),
                reason=str(row.get("reason") or ""),
            )
        )
    return cases


def default_tests_path(target: FunctionTarget) -> Path | None:
    stem = target.module_path.stem
    candidates = [
        target.module_path.with_name(f"{stem}_tests.json"),
        target.module_path.with_name(f"{target.name.split('.')[-1]}_tests.json"),
    ]
    for path in candidates:
        if path.exists():
            return path
    return None


def _load_module(module_path: Path) -> object:
    digest = hashlib.sha1(str(module_path).encode("utf-8")).hexdigest()[:12]
    module_name = f"speccheck_target_{module_path.stem}_{digest}"
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"could not import target module: {module_path}")

    module = importlib.util.module_from_spec(spec)
    parent = str(module_path.parent)
    inserted = False
    if parent not in sys.path:
        sys.path.insert(0, parent)
        inserted = True
    try:
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
    finally:
        if inserted:
            try:
                sys.path.remove(parent)
            except ValueError:
                pass
    return module
