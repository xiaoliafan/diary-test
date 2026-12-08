"""Contract synchronization checks for OpenAPI, mocks, and API models."""

from __future__ import annotations

from importlib import import_module
from pathlib import Path
import pkgutil
from typing import Any, get_args, get_origin

import pytest
from pydantic import BaseModel
import yaml

import api.models as api_models
from api.models.responses import (
    DeleteResult,
    DiaryPageResponse,
    DiaryResponse,
    ErrorResponse,
)
from framework.api_coverage import HTTP_METHODS
from framework.settings import PROJECT_ROOT
from mocks.engine import MockEngine, build_default_engine


CONTRACT_PATH = PROJECT_ROOT / "contract" / "openapi.yaml"
ROUTES_DIR = PROJECT_ROOT / "mocks" / "routes"
ROUTE_FILES = sorted(ROUTES_DIR.glob("*.yaml"))


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as stream:
        return yaml.safe_load(stream) or {}


def _discover_model_contracts() -> tuple[tuple[str, type[BaseModel]], ...]:
    contracts: dict[type[BaseModel], str] = {}
    for module_info in pkgutil.iter_modules(api_models.__path__):
        module = import_module(f"{api_models.__name__}.{module_info.name}")
        for value in vars(module).values():
            if not isinstance(value, type) or not issubclass(value, BaseModel):
                continue
            if value is BaseModel:
                continue
            schema_name = getattr(value, "OPENAPI_SCHEMA_NAME", None)
            if schema_name:
                contracts[value] = schema_name
    return tuple(
        sorted(
            ((schema_name, model) for model, schema_name in contracts.items()),
            key=lambda item: (item[0], item[1].__name__),
        )
    )


MODEL_CONTRACTS = _discover_model_contracts()
OPENAPI_NAME_BY_MODEL = {
    model: schema_name
    for schema_name, model in MODEL_CONTRACTS
}


@pytest.fixture(scope="module")
def contract() -> dict[str, Any]:
    return _load_yaml(CONTRACT_PATH)


@pytest.fixture
def mock_engine() -> MockEngine:
    return build_default_engine(PROJECT_ROOT)


def _openapi_operations(contract: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    operations: dict[tuple[str, str], dict[str, Any]] = {}
    operation_ids: list[str] = []
    for path, path_item in (contract.get("paths") or {}).items():
        for method, detail in (path_item or {}).items():
            if method.lower() not in HTTP_METHODS:
                continue
            operation_id = detail.get("operationId")
            assert operation_id, f"{method.upper()} {path} 缺少 operationId"
            operation_ids.append(operation_id)
            operations[(method.upper(), path)] = detail
    assert len(operation_ids) == len(set(operation_ids)), "OpenAPI operationId 必须唯一"
    return operations


def _load_routes(route_file: Path) -> list[dict[str, Any]]:
    return _load_yaml(route_file).get("routes") or []


@pytest.mark.parametrize("route_file", ROUTE_FILES, ids=lambda path: path.stem)
def test_mock_routes_match_openapi_operations(
    route_file: Path,
    contract: dict[str, Any],
) -> None:
    expected = _openapi_operations(contract)
    actual: dict[tuple[str, str], str] = {}

    for route in _load_routes(route_file):
        key = (route["method"].upper(), route["path"])
        assert key not in actual, f"{route_file.name} 中 Mock 路由重复：{key[0]} {key[1]}"
        assert key in expected, f"{route_file.name} 包含 OpenAPI 未声明路由：{key[0]} {key[1]}"
        actual[key] = route["operation_id"]

    for key, operation_id in actual.items():
        assert operation_id == expected[key]["operationId"]


def test_all_route_files_cover_openapi_operations(
    contract: dict[str, Any],
) -> None:
    expected = _openapi_operations(contract)
    actual: dict[tuple[str, str], str] = {}

    for route_file in ROUTE_FILES:
        for route in _load_routes(route_file):
            key = (route["method"].upper(), route["path"])
            assert key not in actual, f"多个 Mock 路由文件重复声明：{key[0]} {key[1]}"
            actual[key] = route["operation_id"]

    assert actual.keys() == expected.keys()
    for key, operation_id in actual.items():
        assert operation_id == expected[key]["operationId"]


@pytest.mark.parametrize("route_file", ROUTE_FILES, ids=lambda path: path.stem)
def test_mock_route_handlers_are_registered(
    route_file: Path,
    mock_engine: MockEngine,
) -> None:
    route_handlers = [route["handler"] for route in _load_routes(route_file)]

    assert set(route_handlers) <= set(mock_engine.handlers)
    assert all(callable(mock_engine.handlers[name]) for name in route_handlers)


def test_mock_handler_registry_has_no_orphans(
    mock_engine: MockEngine,
) -> None:
    route_handlers = {
        route["handler"]
        for route_file in ROUTE_FILES
        for route in _load_routes(route_file)
    }
    assert set(mock_engine.handlers) == route_handlers


def test_all_openapi_schema_references_have_model_checks(
    contract: dict[str, Any],
) -> None:
    referenced_schemas: set[str] = set()
    for operation in _openapi_operations(contract).values():
        request_schema = (
            operation.get("requestBody", {})
            .get("content", {})
            .get("application/json", {})
            .get("schema", {})
        )
        if "$ref" in request_schema:
            referenced_schemas.add(request_schema["$ref"].rsplit("/", 1)[-1])

        for response in (operation.get("responses") or {}).values():
            response_schema = (
                response.get("content", {})
                .get("application/json", {})
                .get("schema", {})
            )
            if "$ref" in response_schema:
                referenced_schemas.add(response_schema["$ref"].rsplit("/", 1)[-1])

    checked_schemas = {schema_name for schema_name, _ in MODEL_CONTRACTS}
    assert referenced_schemas <= checked_schemas


def _pydantic_type(annotation: Any) -> tuple[str, ...]:
    if annotation is str:
        return ("string",)
    if annotation is int:
        return ("integer",)
    if annotation is bool:
        return ("boolean",)

    origin = get_origin(annotation)
    if origin is list:
        item_type = get_args(annotation)[0]
        return ("array",) + _pydantic_type(item_type)
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        schema_name = OPENAPI_NAME_BY_MODEL.get(annotation)
        assert schema_name, f"{annotation.__name__} 缺少 OPENAPI_SCHEMA_NAME"
        return ("object", schema_name)
    raise AssertionError(f"契约测试未支持的 Pydantic 类型：{annotation!r}")


def _openapi_type(schema: dict[str, Any]) -> tuple[str, ...]:
    reference = schema.get("$ref")
    if reference:
        return ("object", reference.rsplit("/", 1)[-1])

    schema_type = schema.get("type")
    if schema_type == "array":
        return ("array",) + _openapi_type(schema["items"])
    return (schema_type,)


@pytest.mark.parametrize(
    ("schema_name", "model"),
    MODEL_CONTRACTS,
    ids=lambda value: getattr(value, "__name__", str(value)),
)
def test_api_models_match_openapi_schemas(
    contract: dict[str, Any],
    schema_name: str,
    model: type[BaseModel],
) -> None:
    schemas = contract["components"]["schemas"]
    schema = schemas[schema_name]
    properties = schema["properties"]
    required = set(schema.get("required") or [])
    model_fields = model.model_fields

    mappings = {
        name: field.alias or name
        for name, field in model_fields.items()
    }
    assert len(mappings.values()) == len(set(mappings.values()))
    assert set(mappings.values()) == set(properties)
    assert {
        mappings[name]
        for name, field in model_fields.items()
        if field.is_required()
    } == required

    for name, field in model_fields.items():
        api_name = mappings[name]
        api_schema = properties[api_name]
        assert _pydantic_type(field.annotation) == _openapi_type(api_schema), (
            f"{model.__name__}.{name} 与 OpenAPI {schema_name}.{api_name} 类型不一致"
        )
        if "minLength" in api_schema:
            actual = [
                metadata.min_length
                for metadata in field.metadata
                if hasattr(metadata, "min_length")
            ]
            assert actual == [api_schema["minLength"]]


def _assert_mock_response(
    contract: dict[str, Any],
    engine: MockEngine,
    model: type[BaseModel],
    method: str,
    path: str,
    expected_status: int,
    *,
    query: dict[str, str] | None = None,
    payload: Any = None,
) -> dict[str, Any]:
    contract_path = "/" + "/".join(
        "{id}" if part.isdigit() else part
        for part in path.strip("/").split("/")
    )
    operation = _openapi_operations(contract)[(method, contract_path)]
    assert str(expected_status) in operation["responses"], (
        f"{method} {path} 未在 OpenAPI 中声明 {expected_status}"
    )

    response = engine.handle(method, path, query=query, payload=payload)
    assert response.status == expected_status
    model.model_validate(response.payload)
    return response.payload


def test_mock_handler_responses_match_openapi_contract(
    contract: dict[str, Any],
    mock_engine: MockEngine,
) -> None:
    missing_id = "9223372036854775807"

    page = _assert_mock_response(
        contract,
        mock_engine,
        DiaryPageResponse,
        "GET",
        "/api/diaries",
        200,
        query={"page": "1", "pageSize": "10"},
    )
    assert page["items"]

    created = _assert_mock_response(
        contract,
        mock_engine,
        DiaryResponse,
        "POST",
        "/api/diaries",
        201,
        payload={"submitter": "契约测试", "content": "同步校验"},
    )
    diary_path = f"/api/diaries/{created['id']}"

    _assert_mock_response(
        contract,
        mock_engine,
        ErrorResponse,
        "POST",
        "/api/diaries",
        400,
        payload={"submitter": "", "content": "同步校验"},
    )
    _assert_mock_response(
        contract,
        mock_engine,
        DiaryResponse,
        "GET",
        diary_path,
        200,
    )
    _assert_mock_response(
        contract,
        mock_engine,
        ErrorResponse,
        "GET",
        f"/api/diaries/{missing_id}",
        404,
    )
    _assert_mock_response(
        contract,
        mock_engine,
        DiaryResponse,
        "PUT",
        diary_path,
        200,
        payload={"submitter": "契约测试", "content": "更新后的内容"},
    )
    _assert_mock_response(
        contract,
        mock_engine,
        ErrorResponse,
        "PUT",
        f"/api/diaries/{missing_id}",
        404,
        payload={"submitter": "契约测试", "content": "更新后的内容"},
    )
    _assert_mock_response(
        contract,
        mock_engine,
        ErrorResponse,
        "DELETE",
        f"/api/diaries/{missing_id}",
        404,
    )
    _assert_mock_response(
        contract,
        mock_engine,
        DeleteResult,
        "DELETE",
        diary_path,
        200,
    )
