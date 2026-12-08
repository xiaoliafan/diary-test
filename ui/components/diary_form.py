"""Diary create/edit modal component."""

from __future__ import annotations

from playwright.sync_api import Page, expect

from framework.executors.ui import UiExecutor


class DiaryForm:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.root = page.locator("#formMask")
        self.submitter = page.locator("#formSubmitter")
        self.content = page.locator("#formContent")
        self.submitter_error = page.locator("#submitterError")
        self.content_error = page.locator("#contentError")
        self.submit_button = page.locator("#formSubmit")
        self.cancel_button = page.locator("#formCancel")
        self.title = page.locator("#formTitle")
        self.ui = UiExecutor(page)

    def wait_open(self) -> "DiaryForm":
        expect(self.root).to_be_visible()
        return self

    def wait_closed(self) -> None:
        expect(self.root).to_be_hidden()

    def fill(
        self,
        submitter: str | None = None,
        content: str | None = None,
    ) -> "DiaryForm":
        if submitter is not None:
            self.submitter.fill(submitter)
        if content is not None:
            self.content.fill(content)
        return self

    def submit(self) -> None:
        self.submit_button.click()

    def cancel(self) -> None:
        self.cancel_button.click()

    def errors(self) -> tuple[str, str]:
        return self.submitter_error.inner_text(), self.content_error.inner_text()

