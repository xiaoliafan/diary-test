"""One Playwright end-to-end UI flow for diary CRUD."""

from __future__ import annotations

from collections.abc import Callable

import allure
import pytest

from ui.pages.diary_page import DiaryPage


@pytest.mark.ui
@pytest.mark.smoke
def test_create_edit_delete_diary(
    page,
    settings,
    unique_tag: str,
    cleanup_ui_diaries: Callable[[str], None],
) -> None:
    submitter = f"UI用户-{unique_tag}"
    content = f"UI新增内容-{unique_tag}"
    updated_content = f"UI修改内容-{unique_tag}"
    cleanup_ui_diaries(submitter)
    allure.dynamic.title("新增、查询、编辑、删除日记")

    diary_page = DiaryPage(page, settings.ui.base_url, settings.ui.timeout_seconds)
    diary_page.open()
    diary_page.wait_loaded()

    diary_page.click_add().fill(submitter, content).submit()
    diary_page.wait_for_toast("新增成功")
    diary_page.form.wait_closed()

    diary_page.search_by_submitter(submitter)
    diary_page.wait_for_row(submitter, content)

    diary_page.click_action(submitter, "edit")
    diary_page.form.wait_open().fill(content=updated_content).submit()
    diary_page.wait_for_toast("修改成功")
    diary_page.form.wait_closed()

    diary_page.search_by_submitter(submitter)
    diary_page.wait_for_row(submitter, updated_content)

    diary_page.click_action(submitter, "delete")
    diary_page.confirm_delete(submitter)
    diary_page.wait_for_toast("删除成功")

    diary_page.search_by_submitter(submitter)
    diary_page.wait_for_row_absent(submitter)

