"""Playwright browser, trace, screenshot and UI data fixtures."""

from __future__ import annotations

import re
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright

from api.diary_api import DiaryApi
from framework.client.router import RequestRouter
from framework.client.transport import HttpTransport
from framework.settings import DiarySettings


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)


@pytest.fixture(scope="session")
def settings() -> DiarySettings:
    return DiarySettings.load()


@pytest.fixture(scope="session")
def playwright_instance() -> Iterator[Playwright]:
    with sync_playwright() as playwright:
        yield playwright


@pytest.fixture(scope="session")
def browser(
    playwright_instance: Playwright,
    settings: DiarySettings,
) -> Iterator[Browser]:
    browser_type = getattr(playwright_instance, settings.ui.browser)
    launch_options: dict = {"headless": settings.ui.headless}
    if settings.ui.executable_path:
        launch_options["executable_path"] = settings.ui.executable_path
    elif settings.ui.browser_channel:
        launch_options["channel"] = settings.ui.browser_channel
    browser = browser_type.launch(**launch_options)
    try:
        yield browser
    finally:
        browser.close()


@pytest.fixture
def browser_context(
    browser: Browser,
    settings: DiarySettings,
    request: pytest.FixtureRequest,
) -> Iterator[BrowserContext]:
    context = browser.new_context(
        viewport={
            "width": settings.ui.window_width,
            "height": settings.ui.window_height,
        }
    )
    context.tracing.start(screenshots=True, snapshots=True, sources=True)
    try:
        yield context
    finally:
        trace_path = _artifact_path(settings, request.node.name, "traces", ".zip")
        context.tracing.stop(path=str(trace_path))
        context.close()


@pytest.fixture
def page(
    browser_context: BrowserContext,
    settings: DiarySettings,
    request: pytest.FixtureRequest,
) -> Iterator[Page]:
    page = browser_context.new_page()
    page.set_default_timeout(settings.ui.timeout_seconds * 1000)
    try:
        yield page
    finally:
        report = getattr(request.node, "rep_call", None)
        if report is not None and report.failed:
            screenshot_path = _artifact_path(settings, request.node.name, "screenshots", ".png")
            page.screenshot(path=str(screenshot_path), full_page=True)
            source_path = _artifact_path(settings, request.node.name, "pages", ".html")
            source_path.write_text(page.content(), encoding="utf-8")


@pytest.fixture
def unique_tag() -> str:
    return uuid.uuid4().hex[:10]


@pytest.fixture
def ui_api_client(settings: DiarySettings) -> Iterator[DiaryApi]:
    transport = HttpTransport(
        settings.ui.base_url,
        timeout_seconds=settings.ui.timeout_seconds,
        verify_ssl=False,
    )
    router = RequestRouter("real", transport, transport, track_coverage=False)
    try:
        yield DiaryApi(router)
    finally:
        transport.close()


@pytest.fixture
def cleanup_ui_diaries(
    ui_api_client: DiaryApi,
) -> Iterator[Callable[[str], None]]:
    submitters: list[str] = []

    def _register(submitter: str) -> None:
        submitters.append(submitter)

    yield _register
    for submitter in submitters:
        response = ui_api_client.list_diaries(submitter=submitter, page=1, pageSize=100)
        if response.status_code != 200:
            continue
        for item in ui_api_client.parse_page(response).items:
            ui_api_client.delete_diary(item.id)


def _artifact_path(
    settings: DiarySettings,
    test_name: str,
    folder: str,
    suffix: str,
) -> Path:
    safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", test_name)
    directory = settings.project_path(settings.reports.ui_dir) / folder
    directory.mkdir(parents=True, exist_ok=True)
    return directory / f"{safe_name}{suffix}"
