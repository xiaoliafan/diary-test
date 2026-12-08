"""Create diary API flow."""

from __future__ import annotations

from pathlib import Path

import allure
import pytest

from api.diary_api import DiaryApi
from framework.case.loader import case_parameters
from framework.case.schema import ApiCase
from framework.context import VariableContext
from framework.executors.api import ApiExecutor


CASES = Path(__file__).with_suffix(".cases.yaml")


@pytest.mark.api
@pytest.mark.smoke
@pytest.mark.parametrize("case", case_parameters(CASES))
def test_create_diary_flow(
    case: ApiCase,
    context: VariableContext,
    api_executor: ApiExecutor,
    api_client: DiaryApi,
    unique_tag: str,
    diary_cleanup,
) -> None:
    submitter = f"接口创建-{unique_tag}"
    content = f"自动化创建内容-{unique_tag}"
    context.update({"submitter": submitter, "content": content})

    allure.dynamic.title(case.name)
    response = api_executor.execute(case, context)
    if case.expected_status != 201:
        return

    created = api_client.parse_diary(response)
    diary_cleanup(created.id)

    fetched = api_client.parse_diary(api_client.get_diary(created.id))
    assert fetched.id == created.id
    assert fetched.submitter == submitter
    assert fetched.content == content
    assert fetched.submit_time > 0
    assert fetched.modify_time >= fetched.submit_time

    updated_content = f"自动化更新内容-{unique_tag}"
    updated = api_client.parse_diary(
        api_client.update_diary(created.id, submitter, updated_content)
    )
    assert updated.id == created.id
    assert updated.submitter == submitter
    assert updated.content == updated_content
    assert updated.modify_time >= updated.submit_time

    refetched = api_client.parse_diary(api_client.get_diary(created.id))
    assert refetched.content == updated_content
