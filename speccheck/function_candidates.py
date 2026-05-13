from __future__ import annotations

import ast
import copy
import datetime as _datetime
import posixpath
import textwrap
import unicodedata
from typing import Any, Callable

from .models import FunctionCandidate, FunctionTarget


def build_function_candidate_ensemble(target: FunctionTarget, max_candidates: int) -> list[FunctionCandidate]:
    candidates: list[FunctionCandidate] = []

    def add(candidate: FunctionCandidate) -> None:
        if len(candidates) < max_candidates and candidate.name not in {item.name for item in candidates}:
            candidates.append(candidate)

    add(
        FunctionCandidate(
            name="target_implementation",
            implementation_class="real_implementation",
            description="The imported target function.",
            evaluator=target.function,
            source="target",
        )
    )

    for candidate in _semantic_candidates(target):
        add(candidate)

    for candidate in _ast_mutation_candidates(target):
        add(candidate)

    return candidates


def _semantic_candidates(target: FunctionTarget) -> list[FunctionCandidate]:
    fn = target.function
    context = f"{target.name} {target.signature_text} {target.docstring}".lower()
    is_path_like = any(token in context for token in ("path", "directory", "file"))
    is_query_like = any(token in context for token in ("query", "querystring", "parse_qs", "param"))
    is_time_like = any(token in context for token in ("date", "time", "timezone", "timestamp"))
    is_bool_like = "-> 'bool'" in target.signature_text or target.name.startswith(("can_", "is_", "has_"))

    candidates: list[FunctionCandidate] = [
        FunctionCandidate(
            name="none_is_invalid",
            implementation_class="none_handling_change",
            description="Raises TypeError when any input contains None.",
            evaluator=lambda *args, **kwargs: _call_with_none_invalid(fn, args, kwargs),
        ),
        FunctionCandidate(
            name="none_as_empty_string",
            implementation_class="none_handling_change",
            description="Treats None inputs as empty strings before calling the target.",
            evaluator=lambda *args, **kwargs: fn(
                *[_map_values(arg, lambda value: "" if value is None else value) for arg in args],
                **{
                    key: _map_values(value, lambda inner: "" if inner is None else inner)
                    for key, value in kwargs.items()
                },
            ),
        ),
        FunctionCandidate(
            name="strip_string_inputs",
            implementation_class="whitespace_normalization_change",
            description="Strips leading and trailing whitespace from all string inputs.",
            evaluator=lambda *args, **kwargs: fn(
                *[_map_values(arg, lambda value: value.strip() if isinstance(value, str) else value) for arg in args],
                **{
                    key: _map_values(value, lambda inner: inner.strip() if isinstance(inner, str) else inner)
                    for key, value in kwargs.items()
                },
            ),
        ),
        FunctionCandidate(
            name="casefold_string_inputs",
            implementation_class="unicode_case_change",
            description="Case-folds string inputs before calling the target.",
            evaluator=lambda *args, **kwargs: fn(
                *[_map_values(arg, lambda value: value.casefold() if isinstance(value, str) else value) for arg in args],
                **{
                    key: _map_values(value, lambda inner: inner.casefold() if isinstance(inner, str) else inner)
                    for key, value in kwargs.items()
                },
            ),
        ),
        FunctionCandidate(
            name="ascii_fold_string_output",
            implementation_class="unicode_normalization_change",
            description="Normalizes Unicode output to ASCII-compatible text.",
            evaluator=lambda *args, **kwargs: _map_values(
                fn(*args, **kwargs),
                lambda value: _ascii_fold(value) if isinstance(value, str) else value,
            ),
        ),
        FunctionCandidate(
            name="sort_collection_output",
            implementation_class="ordering_instability_change",
            description="Sorts list-like and mapping-like output recursively.",
            evaluator=lambda *args, **kwargs: _sort_collections(fn(*args, **kwargs)),
        ),
        FunctionCandidate(
            name="dedupe_sequence_output",
            implementation_class="deduplication_change",
            description="Removes repeated values from list-like output recursively.",
            evaluator=lambda *args, **kwargs: _dedupe_sequences(fn(*args, **kwargs)),
        ),
        FunctionCandidate(
            name="round_float_output",
            implementation_class="float_precision_change",
            description="Rounds floating-point output recursively to two decimal places.",
            evaluator=lambda *args, **kwargs: _map_values(
                fn(*args, **kwargs),
                lambda value: round(value, 2) if isinstance(value, float) else value,
            ),
        ),
    ]

    if is_time_like:
        candidates.append(
            FunctionCandidate(
                name="drop_timezone_output",
                implementation_class="timezone_handling_change",
                description="Drops timezone information from date/time output.",
                evaluator=lambda *args, **kwargs: _drop_timezone(fn(*args, **kwargs)),
            )
        )
    if is_path_like:
        candidates.extend(
            [
                FunctionCandidate(
                    name="drop_trailing_separator_output",
                    implementation_class="boundary_condition_change",
                    description="Removes trailing slash output except for root.",
                    evaluator=lambda *args, **kwargs: _drop_trailing_separator(fn(*args, **kwargs)),
                ),
                FunctionCandidate(
                    name="preserve_trailing_separator_output",
                    implementation_class="boundary_condition_change",
                    description="Preserves a trailing slash when the first string input has one.",
                    evaluator=lambda *args, **kwargs: _preserve_trailing_separator(fn(*args, **kwargs), args, kwargs),
                ),
            ]
        )
    if is_query_like:
        candidates.append(
            FunctionCandidate(
                name="first_value_for_lists_output",
                implementation_class="querystring_semantics_change",
                description="Collapses list values in mappings to their first value.",
                evaluator=lambda *args, **kwargs: _first_value_lists(fn(*args, **kwargs)),
            )
        )
    if is_bool_like:
        candidates.append(
            FunctionCandidate(
                name="invert_boolean_output",
                implementation_class="boolean_boundary_change",
                description="Inverts boolean output to expose weak boolean assertions.",
                evaluator=lambda *args, **kwargs: _invert_bool(fn(*args, **kwargs)),
            )
        )

    if is_path_like:
        candidates.extend(_path_specific_candidates(target))

    return candidates


def _path_specific_candidates(target: FunctionTarget) -> list[FunctionCandidate]:
    def posix_norm_candidate(path: Any, *args: Any, **kwargs: Any) -> str:
        if path is None:
            raise TypeError("path must be a string")
        value = str(path).replace("\\", "/").strip()
        normalized = posixpath.normpath(value)
        return "" if normalized == "." and value == "" else normalized

    def keep_empty_segments_candidate(path: Any, *args: Any, **kwargs: Any) -> str:
        if path is None:
            return ""
        value = str(path).replace("\\", "/").strip()
        parts = [part for part in value.split("/") if part != "."]
        normalized = "/".join(parts)
        if value.startswith("/") and not normalized.startswith("/"):
            normalized = "/" + normalized
        return normalized

    return [
        FunctionCandidate(
            name="posixpath_normpath_candidate",
            implementation_class="independent_path_normalizer",
            description="Uses posixpath.normpath-style dot and dot-dot semantics.",
            evaluator=posix_norm_candidate,
        ),
        FunctionCandidate(
            name="preserve_empty_path_segments_candidate",
            implementation_class="edge_case_handling_change",
            description="Preserves repeated separator empty segments instead of deduping them.",
            evaluator=keep_empty_segments_candidate,
        ),
    ]


def _ast_mutation_candidates(target: FunctionTarget) -> list[FunctionCandidate]:
    if not target.source:
        return []

    mutations: list[tuple[str, str, ast.NodeTransformer]] = [
        (
            "ast_compare_boundary_flip",
            "boundary_condition_change",
            _ComparisonBoundaryMutator(),
        ),
        (
            "ast_bool_operator_flip",
            "boolean_logic_change",
            _BooleanOperatorMutator(),
        ),
        (
            "ast_numeric_plus_one",
            "off_by_one_change",
            _NumericConstantMutator(delta=1),
        ),
        (
            "ast_numeric_minus_one",
            "off_by_one_change",
            _NumericConstantMutator(delta=-1),
        ),
        (
            "ast_string_empty_boundary",
            "edge_case_handling_change",
            _StringBoundaryMutator(),
        ),
    ]

    candidates: list[FunctionCandidate] = []
    for name, implementation_class, transformer in mutations:
        mutant = _compile_mutant(target, transformer)
        if mutant is None:
            continue
        candidates.append(
            FunctionCandidate(
                name=name,
                implementation_class=implementation_class,
                description=f"AST-level mutation of {target.name}: {name.replace('_', ' ')}.",
                evaluator=mutant,
            )
        )
    return candidates


def _compile_mutant(target: FunctionTarget, transformer: ast.NodeTransformer) -> Callable[..., Any] | None:
    source = textwrap.dedent(target.source)
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None

    transformer = copy.deepcopy(transformer)
    mutated = transformer.visit(tree)
    ast.fix_missing_locations(mutated)
    if not getattr(transformer, "changed", False):
        return None

    namespace = dict(target.function.__globals__)
    try:
        exec(compile(mutated, filename=f"<speccheck-mutant:{target.name}>", mode="exec"), namespace)
    except Exception:
        return None

    leaf_name = target.name.split(".")[-1]
    mutant = namespace.get(leaf_name)
    return mutant if callable(mutant) else None


class _ComparisonBoundaryMutator(ast.NodeTransformer):
    changed = False

    def visit_Compare(self, node: ast.Compare) -> ast.AST:
        self.generic_visit(node)
        replacements = {
            ast.Eq: ast.NotEq,
            ast.NotEq: ast.Eq,
            ast.Lt: ast.LtE,
            ast.LtE: ast.Lt,
            ast.Gt: ast.GtE,
            ast.GtE: ast.Gt,
            ast.Is: ast.IsNot,
            ast.IsNot: ast.Is,
            ast.In: ast.NotIn,
            ast.NotIn: ast.In,
        }
        for index, op in enumerate(node.ops):
            replacement = replacements.get(type(op))
            if replacement is not None:
                node.ops[index] = replacement()
                self.changed = True
        return node


class _BooleanOperatorMutator(ast.NodeTransformer):
    changed = False

    def visit_BoolOp(self, node: ast.BoolOp) -> ast.AST:
        self.generic_visit(node)
        if isinstance(node.op, ast.And):
            node.op = ast.Or()
            self.changed = True
        elif isinstance(node.op, ast.Or):
            node.op = ast.And()
            self.changed = True
        return node


class _NumericConstantMutator(ast.NodeTransformer):
    changed = False

    def __init__(self, delta: int) -> None:
        self.delta = delta

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        if isinstance(node.value, int) and not isinstance(node.value, bool):
            self.changed = True
            return ast.copy_location(ast.Constant(value=node.value + self.delta), node)
        return node


class _StringBoundaryMutator(ast.NodeTransformer):
    changed = False

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        if node.value == "":
            self.changed = True
            return ast.copy_location(ast.Constant(value=None), node)
        if node.value == "/":
            self.changed = True
            return ast.copy_location(ast.Constant(value=""), node)
        return node


def _call_with_none_invalid(fn: Callable[..., Any], args: tuple[Any, ...], kwargs: dict[str, Any]) -> Any:
    if any(_contains_none(value) for value in args) or any(_contains_none(value) for value in kwargs.values()):
        raise TypeError("None is invalid")
    return fn(*args, **kwargs)


def _contains_none(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, dict):
        return any(_contains_none(item) for item in value.values())
    if isinstance(value, (list, tuple, set)):
        return any(_contains_none(item) for item in value)
    return False


def _map_values(value: Any, transform: Callable[[Any], Any]) -> Any:
    if isinstance(value, dict):
        return {key: _map_values(inner, transform) for key, inner in value.items()}
    if isinstance(value, tuple):
        return tuple(_map_values(inner, transform) for inner in value)
    if isinstance(value, list):
        return [_map_values(inner, transform) for inner in value]
    return transform(value)


def _ascii_fold(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    return normalized.encode("ascii", "ignore").decode("ascii")


def _sort_collections(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: _sort_collections(inner)
            for key, inner in sorted(value.items(), key=lambda item: repr(item[0]))
        }
    if isinstance(value, list):
        return sorted((_sort_collections(inner) for inner in value), key=repr)
    if isinstance(value, tuple):
        return tuple(sorted((_sort_collections(inner) for inner in value), key=repr))
    return value


def _dedupe_sequences(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _dedupe_sequences(inner) for key, inner in value.items()}
    if isinstance(value, tuple):
        return tuple(_dedupe_sequences(list(value)))
    if isinstance(value, list):
        deduped: list[Any] = []
        seen: set[str] = set()
        for item in value:
            marker = repr(item)
            if marker not in seen:
                seen.add(marker)
                deduped.append(_dedupe_sequences(item))
        return deduped
    return value


def _drop_timezone(value: Any) -> Any:
    if isinstance(value, _datetime.datetime) and value.tzinfo is not None:
        return value.replace(tzinfo=None)
    if isinstance(value, dict):
        return {key: _drop_timezone(inner) for key, inner in value.items()}
    if isinstance(value, list):
        return [_drop_timezone(inner) for inner in value]
    if isinstance(value, tuple):
        return tuple(_drop_timezone(inner) for inner in value)
    if isinstance(value, str):
        if value.endswith("Z"):
            return value[:-1]
        if value.endswith("+00:00"):
            return value[:-6]
    return value


def _drop_trailing_separator(value: Any) -> Any:
    if isinstance(value, str) and len(value) > 1:
        return value.rstrip("/")
    return _map_values(value, lambda inner: inner.rstrip("/") if isinstance(inner, str) and len(inner) > 1 else inner)


def _preserve_trailing_separator(value: Any, args: tuple[Any, ...], kwargs: dict[str, Any]) -> Any:
    first_string = next((item for item in list(args) + list(kwargs.values()) if isinstance(item, str)), None)
    if isinstance(value, str) and first_string and first_string.endswith(("/", "\\")) and not value.endswith("/"):
        return value + "/"
    return value


def _first_value_lists(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: _first_value_lists(inner[0] if isinstance(inner, list) and inner else inner)
            for key, inner in value.items()
        }
    if isinstance(value, list):
        return value[0] if value else None
    return value


def _invert_bool(value: Any) -> Any:
    if isinstance(value, bool):
        return not value
    return value
