"""List diaries API flow."""

from __future__ import annotations

from pathlib import Path

import allure
import pytest

from api.models.responses import DiaryResponse
from framework.case.loader import case_parameters
from framework.case.schema import ApiCase
from framework.context import VariableContext
from framework.executors.api import ApiExecutor


CASES = Path(__file__).with_suffix(".cases.yaml")


@pytest.mark.api
@pytest.mark.smoke
@pytest.mark.parametrize("case", case_parameters(CASES))
def test_list_diaries_flow(
    case: ApiCase,
    context: VariableContext,
    api_executor: ApiExecutor,
    created_diary: DiaryResponse,
) -> None:
    context.update(
        {
            "submitter": created_diary.submitter,
            "content": created_diary.content,
        }
    )
    allure.dynamic.title(case.name)
    api_executor.execute(case, context)
    assert context.get("listed_diary_id") == created_diary.id

