"""Playwright UI action helpers."""

from __future__ import annotations

from playwright.sync_api import Locator, Page, expect


class UiExecutor:
    def __init__(self, page: Page, timeout_seconds: float = 10) -> None:
        self.page = page
        self.page.set_default_timeout(timeout_seconds * 1000)

    def click(self, locator: Locator) -> None:
        locator.click()

    def fill(self, locator: Locator, value: str) -> None:
        locator.fill(value)

    def visible(self, locator: Locator, timeout_ms: float = 10000) -> None:
        expect(locator).to_be_visible(timeout=timeout_ms)

    def text(self, locator: Locator) -> str:
        return locator.inner_text()
