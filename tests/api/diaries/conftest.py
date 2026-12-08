"""Diary-domain data factories and cleanup fixtures."""

from __future__ import annotations

from collections.abc import Callable, Iterator
import uuid

import pytest

from api.diary_api import DiaryApi
from api.models.responses import DiaryResponse


@pytest.fixture
def unique_tag() -> str:
    return uuid.uuid4().hex[:10]


@pytest.fixture
def diary_cleanup(api_client: DiaryApi) -> Iterator[Callable[[int], None]]:
    ids: list[int] = []

    def _register(diary_id: int) -> None:
        ids.append(diary_id)

    yield _register
    for diary_id in reversed(ids):
        api_client.delete_diary(diary_id)


@pytest.fixture
def created_diary(
    api_client: DiaryApi,
    unique_tag: str,
) -> Iterator[DiaryResponse]:
    response = api_client.create_diary(
        submitter=f"接口测试-{unique_tag}",
        content=f"列表流程-{unique_tag}",
    )
    diary = api_client.parse_diary(response)
    try:
        yield diary
    finally:
        api_client.delete_diary(diary.id)

