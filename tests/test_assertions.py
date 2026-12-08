"""Assertion engine regression tests."""

from __future__ import annotations

import pytest

from framework.assertions import AssertionFailure, assert_rules
from framework.case.schema import AssertionRule
from framework.context import VariableContext


def _assert_field(payload: dict[str, object], operator: str) -> None:
    rule = AssertionRule(path="$.field", operator=operator)
    assert_rules(payload, [rule], VariableContext())


@pytest.mark.parametrize(
    ("payload", "operator"),
    [
        ({"field": None}, "exists"),
        ({}, "not_exists"),
        ({"field": None}, "is_null"),
    ],
)
def test_existence_operators_support_null_and_missing(
    payload: dict[str, object],
    operator: str,
) -> None:
    _assert_field(payload, operator)


@pytest.mark.parametrize(
    ("payload", "operator"),
    [
        ({}, "exists"),
        ({}, "is_null"),
        ({}, "eq"),
    ],
)
def test_missing_path_is_reported_as_assertion_failure(
    payload: dict[str, object],
    operator: str,
) -> None:
    with pytest.raises(AssertionFailure, match="JSONPath 未匹配到数据"):
        _assert_field(payload, operator)


def test_not_exists_fails_for_present_null_value() -> None:
    with pytest.raises(AssertionFailure):
        _assert_field({"field": None}, "not_exists")
