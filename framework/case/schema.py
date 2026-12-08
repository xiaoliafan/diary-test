"""Pydantic schema shared by YAML API cases."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

AssertionOperator = Literal[
    "eq",
    "ne",
    "contains",
    "not_contains",
    "regex",
    "is_true",
    "is_false",
    "is_null",
    "not_null",
    "exists",
    "not_exists",
    "gt",
    "gte",
    "lt",
    "lte",
    "length_eq",
    "type_is",
]


class ExtractRule(BaseModel):
    name: str
    jsonpath: str
    default: Any = None


class AssertionRule(BaseModel):
    path: str | None = None
    operator: AssertionOperator
    expected: Any = None
    message: str | None = None


class ApiCase(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str
    description: str = ""
    method: str
    path: str
    operation_id: str | None = None
    params: dict[str, Any] = Field(default_factory=dict)
    json_body: Any = Field(default=None, alias="json")
    headers: dict[str, str] = Field(default_factory=dict)
    expected_status: int = 200
    extract: list[ExtractRule] = Field(default_factory=list)
    assertions: list[AssertionRule] = Field(default_factory=list)
    response_model: str | None = None

    @field_validator("method")
    @classmethod
    def normalize_method(cls, value: str) -> str:
        return value.upper()


class CaseFile(BaseModel):
    cases: list[ApiCase]
