"""Variable storage, interpolation and JSONPath extraction."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from jsonpath_ng.ext import parse as parse_jsonpath

VAR_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_.-]*)\}")


class VariableContext:
    def __init__(self, values: Mapping[str, Any] | None = None) -> None:
        self._values: dict[str, Any] = dict(values or {})

    def set(self, name: str, value: Any) -> None:
        self._values[name] = value

    def update(self, values: Mapping[str, Any]) -> None:
        self._values.update(values)

    def get(self, name: str, default: Any = None) -> Any:
        return self._values.get(name, default)

    def as_dict(self) -> dict[str, Any]:
        return dict(self._values)

    def render(self, value: Any) -> Any:
        if isinstance(value, str):
            full_match = VAR_PATTERN.fullmatch(value)
            if full_match:
                return self._resolve_name(full_match.group(1))
            return VAR_PATTERN.sub(lambda match: str(self._resolve_name(match.group(1))), value)
        if isinstance(value, list):
            return [self.render(item) for item in value]
        if isinstance(value, dict):
            return {key: self.render(item) for key, item in value.items()}
        return value

    def _resolve_name(self, name: str) -> Any:
        current: Any = self._values
        for part in name.split("."):
            if not isinstance(current, Mapping) or part not in current:
                raise KeyError(f"上下文中不存在变量：{name}")
            current = current[part]
        return current


def jsonpath_first(payload: Any, expression: str) -> Any:
    found, value = jsonpath_first_match(payload, expression)
    if not found:
        raise KeyError(f"JSONPath 未匹配到数据：{expression}")
    return value


def jsonpath_first_match(payload: Any, expression: str) -> tuple[bool, Any]:
    matches = [match.value for match in parse_jsonpath(expression).find(payload)]
    if not matches:
        return False, None
    return True, matches[0]


def extract_variables(
    payload: Any,
    rules: list[Any],
    context: VariableContext,
) -> dict[str, Any]:
    extracted: dict[str, Any] = {}
    for rule in rules:
        try:
            value = jsonpath_first(payload, rule.jsonpath)
        except KeyError:
            if rule.default is None:
                raise
            value = rule.default
        context.set(rule.name, value)
        extracted[rule.name] = value
    return extracted
