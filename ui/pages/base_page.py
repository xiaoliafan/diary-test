"""Base Playwright page object."""

from __future__ import annotations

from playwright.sync_api import Locator, Page, expect


class BasePage:
    def __init__(self, page: Page, base_url: str, timeout_seconds: float = 10) -> None:
        self.page = page
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.page.set_default_timeout(timeout_seconds * 1000)

    def open(self, path: str = "/") -> None:
        self.page.goto(f"{self.base_url}{path}", wait_until="domcontentloaded")

    def locator(self, selector: str) -> Locator:
        return self.page.locator(selector)

    def expect_visible(self, selector: str) -> None:
        expect(self.locator(selector)).to_be_visible()

    def expect_text(self, selector: str, text: str) -> None:
        expect(self.locator(selector)).to_have_text(text)

