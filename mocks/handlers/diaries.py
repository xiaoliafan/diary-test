"""Handlers for diary CRUD routes."""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from api.models.requests import DiaryCreateRequest
from mocks.state import MockDiaryState


def list_diaries(state: MockDiaryState, request: Any) -> tuple[int, Any]:
    query = request.query
    page = _positive_int(query.get("page"), 1)
    page_size = min(100, _positive_int(query.get("pageSize"), 10))
    return 200, state.list(
        page=page,
        page_size=page_size,
        submitter=query.get("submitter"),
        content=query.get("content"),
    )


def create_diary(state: MockDiaryState, request: Any) -> tuple[int, Any]:
    submitter, content, error = _validated_fields(request.json)
    if error:
        return 400, {"error": error}
    return 201, state.create(submitter, content).as_dict()


def get_diary(state: MockDiaryState, request: Any) -> tuple[int, Any]:
    item = state.get(request.path_params["id"])
    if item is None:
        return 404, {"error": "日记不存在"}
    return 200, item.as_dict()


def update_diary(state: MockDiaryState, request: Any) -> tuple[int, Any]:
    submitter, content, error = _validated_fields(request.json)
    if error:
        return 400, {"error": error}
    item = state.update(request.path_params["id"], submitter, content)
    if item is None:
        return 404, {"error": "日记不存在"}
    return 200, item.as_dict()


def delete_diary(state: MockDiaryState, request: Any) -> tuple[int, Any]:
    if not state.delete(request.path_params["id"]):
        return 404, {"error": "日记不存在"}
    return 200, {"ok": True}


def _validated_fields(payload: Any) -> tuple[str, str, str | None]:
    if not isinstance(payload, dict):
        return "", "", "请求数据格式不正确"

    normalized = {
        field_name: str(payload.get(field_name) or "").strip()
        for field_name in DiaryCreateRequest.model_fields
    }
    try:
        request = DiaryCreateRequest.model_validate(normalized)
    except ValidationError:
        return "", "", "提交人和提交内容不能为空"
    return request.submitter, request.content, None


def _positive_int(value: Any, fallback: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return fallback
    return parsed if parsed > 0 else fallback
