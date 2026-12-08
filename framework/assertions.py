"""Operator-based assertion engine used by YAML test cases."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

from framework.context import VariableContext, jsonpath_first_match


class AssertionFailure(AssertionError):
    pass


def _contains(actual: Any, expected: Any) -> bool:
    if isinstance(actual, MappingLike):
        return expected in actual
    if isinstance(actual, Iterable) and not isinstance(actual, (str, bytes)):
        return expected in actual
    return str(expected) in str(actual)


MappingLike = dict


def assert_operator(
    actual: Any,
    operator: str,
    expected: Any = None,
    message: str | None = None,
    *,
    present: bool | None = None,
) -> None:
    exists = actual is not None if present is None else present
    checks = {
        "eq": lambda: actual == expected,
        "ne": lambda: actual != expected,
        "contains": lambda: _contains(actual, expected),
        "not_contains": lambda: not _contains(actual, expected),
        "regex": lambda: re.search(str(expected), str(actual)) is not None,
        "is_true": lambda: actual is True,
        "is_false": lambda: actual is False,
        "is_null": lambda: actual is None,
        "not_null": lambda: actual is not None,
        "exists": lambda: exists,
        "not_exists": lambda: not exists,
        "gt": lambda: actual > expected,
        "gte": lambda: actual >= expected,
        "lt": lambda: actual < expected,
        "lte": lambda: actual <= expected,
        "length_eq": lambda: len(actual) == expected,
        "type_is": lambda: type(actual).__name__ == expected,
    }
    if operator not in checks:
        raise AssertionFailure(f"不支持的断言操作符：{operator}")
    if present is False and operator != "not_exists":
        detail = message or f"断言失败：JSONPath 未匹配到数据，operator={operator}"
        raise AssertionFailure(detail)
    if not checks[operator]():
        detail = message or f"断言失败：actual={actual!r}, operator={operator}, expected={expected!r}"
        raise AssertionFailure(detail)


def assert_rules(
    payload: Any,
    rules: list[Any],
    context: VariableContext,
) -> None:
    for rule in rules:
        path = context.render(rule.path) if rule.path else None
        present = True
        if path:
            present, actual = jsonpath_first_match(payload, path)
        else:
            actual = payload
        expected = context.render(rule.expected)
        message = context.render(rule.message) if rule.message else None
        assert_operator(actual, rule.operator, expected, message, present=present)
