"""Shared API fixtures."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
import responses

from api.diary_api import DiaryApi
from framework.case.schema import ApiCase
from framework.client.router import RequestRouter
from framework.client.transport import HttpTransport
from framework.context import VariableContext
from framework.executors.api import ApiExecutor
from framework.settings import PROJECT_ROOT, DiarySettings
from mocks.engine import build_default_engine


@pytest.fixture(scope="session")
def settings() -> DiarySettings:
    return DiarySettings.load()


@pytest.fixture(scope="session")
def router(settings: DiarySettings) -> Iterator[RequestRouter]:
    real = HttpTransport(
        settings.api.base_url,
        timeout_seconds=settings.api.timeout_seconds,
        verify_ssl=settings.api.verify_ssl,
    )
    mock = HttpTransport(
        settings.api.mock_base_url,
        timeout_seconds=settings.api.timeout_seconds,
        verify_ssl=False,
    )
    router = RequestRouter(settings.mode, real, mock, track_coverage=True)
    responses_mock: responses.RequestsMock | None = None
    if settings.mode in {"mock", "hybrid"}:
        responses_mock = responses.RequestsMock(assert_all_requests_are_fired=False)
        build_default_engine(PROJECT_ROOT).register_responses(
            responses_mock,
            settings.api.mock_base_url,
        )
        responses_mock.start()
    try:
        yield router
    finally:
        if responses_mock is not None:
            responses_mock.stop()
            responses_mock.reset()
        router.close()


@pytest.fixture
def api_client(router: RequestRouter) -> DiaryApi:
    return DiaryApi(router)


@pytest.fixture
def context() -> VariableContext:
    return VariableContext()


@pytest.fixture
def api_executor(router: RequestRouter) -> ApiExecutor:
    return ApiExecutor(router)


@pytest.fixture
def execute_api_case(api_executor: ApiExecutor, context: VariableContext):
    def _execute(case: ApiCase):
        return api_executor.execute(case, context)

    return _execute
