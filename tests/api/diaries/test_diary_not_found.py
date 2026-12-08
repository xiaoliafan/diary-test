"""Diary not-found API cases."""

from __future__ import annotations

from pathlib import Path

import allure
import pytest

from framework.case.loader import case_parameters
from framework.case.schema import ApiCase
from framework.context import VariableContext
from framework.executors.api import ApiExecutor


CASES = Path(__file__).with_suffix(".cases.yaml")


@pytest.mark.api
@pytest.mark.parametrize("case", case_parameters(CASES))
def test_diary_not_found(
    case: ApiCase,
    context: VariableContext,
    api_executor: ApiExecutor,
) -> None:
    allure.dynamic.title(case.name)
    api_executor.execute(case, context)
