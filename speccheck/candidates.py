from __future__ import annotations

import re

from .models import Candidate, Spec


def _python_fullmatch(pattern: str, text: str) -> bool:
    return re.fullmatch(pattern, text) is not None


def _python_search(pattern: str, text: str) -> bool:
    return re.search(pattern, text) is not None


def _literal_fullmatch(pattern: str, text: str) -> bool:
    cleaned = pattern
    if cleaned.startswith("^"):
        cleaned = cleaned[1:]
    if cleaned.endswith("$"):
        cleaned = cleaned[:-1]
    cleaned = cleaned.replace("\\.", ".").replace("\\*", "*").replace("\\+", "+").replace("\\?", "?")
    return cleaned == text


def _lite_fullmatch(pattern: str, text: str) -> bool:
    if _contains_unsupported_regex(pattern):
        raise ValueError("unsupported regex feature")
    tokens = _tokenize_lite(pattern)
    return _match_tokens(tokens, text, 0, 0)


def _contains_unsupported_regex(pattern: str) -> bool:
    unsupported = set("[]{}|()")
    escaped = False
    for char in pattern:
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if char in unsupported:
            return True
    return False


def _tokenize_lite(pattern: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    index = 0
    while index < len(pattern):
        char = pattern[index]
        if char in "^$":
            index += 1
            continue
        if char == "\\":
            index += 1
            if index >= len(pattern):
                raise ValueError("dangling escape")
            atom = pattern[index]
        else:
            atom = char

        quantifier = ""
        if index + 1 < len(pattern) and pattern[index + 1] in "*+?":
            quantifier = pattern[index + 1]
            index += 1
        tokens.append((atom, quantifier))
        index += 1
    return tokens


def _atom_matches(atom: str, char: str) -> bool:
    return atom == "." or atom == char


def _match_tokens(tokens: list[tuple[str, str]], text: str, token_index: int, text_index: int) -> bool:
    if token_index == len(tokens):
        return text_index == len(text)

    atom, quantifier = tokens[token_index]
    if quantifier == "":
        return (
            text_index < len(text)
            and _atom_matches(atom, text[text_index])
            and _match_tokens(tokens, text, token_index + 1, text_index + 1)
        )
    if quantifier == "?":
        return _match_tokens(tokens, text, token_index + 1, text_index) or (
            text_index < len(text)
            and _atom_matches(atom, text[text_index])
            and _match_tokens(tokens, text, token_index + 1, text_index + 1)
        )

    max_repeat = 0
    cursor = text_index
    while cursor < len(text) and _atom_matches(atom, text[cursor]):
        max_repeat += 1
        cursor += 1

    minimum = 1 if quantifier == "+" else 0
    for count in range(max_repeat, minimum - 1, -1):
        if _match_tokens(tokens, text, token_index + 1, text_index + count):
            return True
    return False


def build_candidate_ensemble(spec: Spec) -> list[Candidate]:
    if spec.domain != "regex":
        raise ValueError("this MVP currently supports regex-like specs")

    return [
        Candidate(
            name="python_re_fullmatch",
            implementation_class="stdlib_fullmatch",
            description="Python re.fullmatch against the entire input.",
            evaluator=_python_fullmatch,
        ),
        Candidate(
            name="lite_recursive_fullmatch",
            implementation_class="independent_recursive_engine",
            description="Small independent full-string matcher for literals, dot, and simple quantifiers.",
            evaluator=_lite_fullmatch,
        ),
        Candidate(
            name="python_re_search",
            implementation_class="substring_search",
            description="Uses search-style matching, a common implementation choice when anchoring is unclear.",
            evaluator=_python_search,
        ),
        Candidate(
            name="literal_fullmatch",
            implementation_class="literal_interpretation",
            description="Treats pattern text mostly literally, exposing missing metacharacter expectations.",
            evaluator=_literal_fullmatch,
        ),
    ]
