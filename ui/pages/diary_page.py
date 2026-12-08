"""Diary list page and delete confirmation interactions."""

from __future__ import annotations

from playwright.sync_api import Locator, expect

from ui.components.diary_form import DiaryForm
from ui.pages.base_page import BasePage


class DiaryPage(BasePage):
    def __init__(self, page, base_url: str, timeout_seconds: float = 10) -> None:
        super().__init__(page, base_url, timeout_seconds)
        self.form = DiaryForm(page)

    def wait_loaded(self) -> None:
        expect(self.locator(".page-head h1")).to_have_text("日记列表")
        expect(self.locator("#diaryBody")).not_to_contain_text("加载中...")

    def click_add(self) -> DiaryForm:
        self.locator("#btnAdd").click()
        return self.form.wait_open()

    def search_by_submitter(self, submitter: str) -> None:
        self.locator("#fSubmitter").fill(submitter)
        self.locator("#btnSearch").click()

    def row_by_submitter(self, submitter: str) -> Locator:
        return self.locator("#diaryBody tr").filter(has_text=submitter)

    def wait_for_row(self, submitter: str, expected_text: str | None = None) -> None:
        row = self.row_by_submitter(submitter)
        expect(row).to_have_count(1)
        if expected_text is not None:
            expect(row).to_contain_text(expected_text)

    def wait_for_row_absent(self, submitter: str) -> None:
        expect(self.row_by_submitter(submitter)).to_have_count(0)

    def click_action(self, submitter: str, action: str) -> None:
        row = self.row_by_submitter(submitter)
        expect(row).to_have_count(1)
        row.locator(f'button[data-action="{action}"]').click()

    def wait_for_toast(self, message: str) -> None:
        toast = self.locator("#toast")
        expect(toast).to_be_visible()
        expect(toast).to_have_text(message)

    def confirm_delete(self, submitter: str) -> None:
        confirm = self.locator("#confirmMask")
        expect(confirm).to_be_visible()
        expect(self.locator("#confirmText")).to_contain_text("确定要删除")
        expect(self.locator("#confirmText")).to_contain_text(submitter)
        self.locator("#confirmOk").click()

