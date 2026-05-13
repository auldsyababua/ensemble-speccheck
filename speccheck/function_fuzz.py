from __future__ import annotations

import inspect
import random
from itertools import product
from typing import Any

from .models import FunctionCase, FunctionTarget, Spec


def generate_function_cases(
    target: FunctionTarget,
    seed_cases: list[FunctionCase],
    spec: Spec | None,
    limit: int,
    seed: int,
    mode: str,
) -> list[FunctionCase]:
    if mode == "tests_only":
        return seed_cases[:limit]

    cases: list[FunctionCase] = []
    seen: set[str] = set()

    def add(case: FunctionCase) -> None:
        key = case.key()
        if key not in seen and len(cases) < limit:
            seen.add(key)
            cases.append(case)

    for case in seed_cases:
        add(case)

    parameters = _supported_parameters(target.signature)
    domains = [_values_for_parameter(name, parameter, target, spec) for name, parameter in parameters]

    baseline_args, baseline_kwargs = _build_call(parameters, [values[0] for values in domains])
    add(
        FunctionCase(
            name="generated_baseline",
            args=baseline_args,
            kwargs=baseline_kwargs,
            source="fuzz",
            reason="baseline generated from function signature",
        )
    )

    for index, ((name, _parameter), values) in enumerate(zip(parameters, domains)):
        for value in values[1:]:
            chosen = [domain[0] for domain in domains]
            chosen[index] = value
            args, kwargs = _build_call(parameters, chosen)
            add(
                FunctionCase(
                    name=f"generated_{name}_{len(cases) + 1}",
                    args=args,
                    kwargs=kwargs,
                    source="fuzz",
                    reason=_reason_for_value(name, value),
                )
            )
            if len(cases) >= limit:
                return cases

    rng = random.Random(seed)
    pair_indexes = list(product(range(len(parameters)), repeat=2))
    pair_indexes = [(left, right) for left, right in pair_indexes if left < right]
    rng.shuffle(pair_indexes)
    for left, right in pair_indexes:
        left_values = domains[left][1:4] or domains[left][:1]
        right_values = domains[right][1:4] or domains[right][:1]
        for left_value in left_values:
            for right_value in right_values:
                chosen = [domain[0] for domain in domains]
                chosen[left] = left_value
                chosen[right] = right_value
                args, kwargs = _build_call(parameters, chosen)
                add(
                    FunctionCase(
                        name=f"generated_pair_{len(cases) + 1}",
                        args=args,
                        kwargs=kwargs,
                        source="fuzz",
                        reason="paired boundary values from signature",
                    )
                )
                if len(cases) >= limit:
                    return cases

    return cases


def _supported_parameters(signature: inspect.Signature) -> list[tuple[str, inspect.Parameter]]:
    parameters: list[tuple[str, inspect.Parameter]] = []
    for name, parameter in signature.parameters.items():
        if parameter.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
            continue
        parameters.append((name, parameter))
    return parameters


def _build_call(
    parameters: list[tuple[str, inspect.Parameter]],
    values: list[Any],
) -> tuple[tuple[Any, ...], dict[str, Any]]:
    args: list[Any] = []
    kwargs: dict[str, Any] = {}
    for (name, parameter), value in zip(parameters, values):
        if parameter.kind == inspect.Parameter.KEYWORD_ONLY:
            kwargs[name] = value
        else:
            args.append(value)
    return tuple(args), kwargs


def _values_for_parameter(
    name: str,
    parameter: inspect.Parameter,
    target: FunctionTarget,
    spec: Spec | None,
) -> list[Any]:
    lowered = f"{target.name} {name} {target.docstring} {spec.body if spec else ''}".lower()
    parameter_text = f"{name} {parameter.annotation} {parameter.default}".lower()
    annotation = parameter.annotation
    values: list[Any]

    if _looks_like_mapping(parameter_text):
        values = _mapping_values(lowered)
    elif _looks_like_sequence(parameter_text, annotation, parameter.default):
        values = _sequence_values(lowered)
    elif _is_bool(annotation) or isinstance(parameter.default, bool) or _contains(parameter_text, "flag", "enabled", "allow"):
        values = [parameter.default if isinstance(parameter.default, bool) else False, True]
    elif _is_int(annotation) or isinstance(parameter.default, int) and not isinstance(parameter.default, bool):
        values = [parameter.default if isinstance(parameter.default, int) else 0, 1, -1, 2, 3, 10]
    elif _is_float(annotation) or isinstance(parameter.default, float):
        values = [parameter.default if isinstance(parameter.default, float) else 0.0, 0.1, 1.0, -1.0, 1.2345]
    else:
        values = _string_values(lowered)

    if parameter.default is not inspect._empty and parameter.default not in values:
        values.insert(0, parameter.default)
    if _allows_none(annotation, parameter.default) and None not in values:
        values.append(None)
    return _dedupe(values)


def _string_values(lowered: str) -> list[Any]:
    if _contains(lowered, "path", "file", "directory"):
        return [
            "",
            "/",
            ".",
            "./a",
            "a/b",
            "a//b",
            "/a//b/",
            " a/b ",
            "a\\b",
            "a/./b",
            "a/../b",
            "ümlaut/ß",
            None,
        ]
    if _contains(lowered, "url", "uri", "host"):
        return [
            "",
            "example.com",
            "https://example.com/a?b=1",
            "HTTP://Example.COM:443/a",
            "//example.com/path",
            "https://example.com/%7Euser",
            "https://example.com/a b",
            None,
        ]
    if _contains(lowered, "query", "querystring", "param"):
        return [
            "",
            "a=1&b=2",
            "a=1&a=2",
            "empty=&flag",
            "q=a+b",
            "q=a%20b",
            "weird=%ZZ",
            None,
        ]
    if _contains(lowered, "date", "time", "timezone", "timestamp"):
        return [
            "",
            "2024-01-02",
            "2024-02-29",
            "2023-02-29",
            "2024-01-02T03:04:05Z",
            "2024-01-02T03:04:05+00:00",
            "01/02/2024",
            "2024-01-02 ",
            None,
        ]
    if _contains(lowered, "role", "permission", "action"):
        return ["read", "write", "delete", "admin", "owner", "", None]
    return ["", " ", "a", " A ", "a\nb", "é", "None", None]


def _mapping_values(lowered: str) -> list[dict[str, Any] | None]:
    if _contains(lowered, "config"):
        return [
            {},
            {"host": "localhost", "port": 8080, "debug": False},
            {"host": "", "port": 0},
            {"host": "localhost", "port": "8080"},
            {"host": "localhost", "port": 65536},
            {"timeout": None},
            None,
        ]
    if _contains(lowered, "permission", "user"):
        return [
            {},
            {"id": 1, "role": "user"},
            {"id": 1, "role": "admin"},
            {"id": 2, "role": "owner"},
            {"disabled": True},
            None,
        ]
    return [{}, {"a": 1}, {"a": 1, "b": None}, None]


def _sequence_values(lowered: str) -> list[list[Any] | None]:
    if _contains(lowered, "role", "permission"):
        return [[], ["user"], ["admin"], ["user", "admin"], ["user", "user"], None]
    return [[], ["a"], ["a", "a"], [1, 2], None]


def _reason_for_value(name: str, value: Any) -> str:
    if value is None:
        return f"{name} None/null handling"
    if value == "":
        return f"{name} empty value"
    if isinstance(value, str):
        if value != value.strip():
            return f"{name} surrounding whitespace"
        if "//" in value or "\\\\" in value or "\\" in value:
            return f"{name} separator normalization"
        if any(ord(char) > 127 for char in value):
            return f"{name} Unicode handling"
        if "Z" in value or "+" in value and "T" in value:
            return f"{name} timezone handling"
    if isinstance(value, (int, float)) and value in (-1, 0, 1):
        return f"{name} boundary value"
    if isinstance(value, list) and len(value) != len(set(map(repr, value))):
        return f"{name} deduplication behavior"
    return f"{name} generated edge value"


def _dedupe(values: list[Any]) -> list[Any]:
    deduped: list[Any] = []
    seen: set[str] = set()
    for value in values:
        marker = repr(value)
        if marker not in seen:
            seen.add(marker)
            deduped.append(value)
    return deduped


def _contains(text: str, *needles: str) -> bool:
    return any(needle in text for needle in needles)


def _is_bool(annotation: Any) -> bool:
    return annotation is bool or annotation == "bool"


def _is_int(annotation: Any) -> bool:
    return annotation is int or annotation == "int"


def _is_float(annotation: Any) -> bool:
    return annotation is float or annotation == "float"


def _allows_none(annotation: Any, default: Any) -> bool:
    return default is None or "None" in str(annotation) or "Optional" in str(annotation)


def _looks_like_mapping(lowered: str) -> bool:
    return _contains(lowered, "config", "mapping", "dict", "payload", "record")


def _looks_like_sequence(lowered: str, annotation: Any, default: Any) -> bool:
    return (
        _contains(lowered, "roles", "permissions", "items", "list")
        or "list" in str(annotation).lower()
        or isinstance(default, list)
    )
