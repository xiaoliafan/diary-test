"""Global pytest options, markers, Allure labels and coverage hooks."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import allure
import pytest

from framework.api_coverage import build_coverage_report, tracker, write_coverage_report
from framework.settings import DiarySettings


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--env",
        action="store",
        default=os.getenv("DIARY_ENV", "dev"),
        choices=("dev", "test", "staging"),
        help="Configuration environment",
    )
    parser.addoption(
        "--mode",
        action="store",
        default=os.getenv("DIARY_MODE", "real"),
        choices=("real", "mock", "hybrid"),
        help="API routing mode",
    )
    parser.addoption(
        "--base-url",
        action="store",
        default=None,
        help="Override API and UI base URL",
    )


def pytest_configure(config: pytest.Config) -> None:
    env = config.getoption("--env")
    mode = config.getoption("--mode")
    base_url = config.getoption("--base-url")
    os.environ["DIARY_ENV"] = env
    os.environ["DIARY_MODE"] = mode
    if base_url:
        os.environ["DIARY_API__BASE_URL"] = base_url
        os.environ["DIARY_UI__BASE_URL"] = base_url


@pytest.fixture(autouse=True)
def allure_labels(request: pytest.FixtureRequest) -> None:
    suite = "UI" if request.node.get_closest_marker("ui") else "API"
    allure.dynamic.feature("MotoTest 日记平台")
    allure.dynamic.story(f"{suite} 自动化")
    allure.dynamic.tag(suite)


def _write_interface_coverage_report() -> None:
    settings = DiarySettings.load()
    contract_path: Path = settings.project_path(settings.reports.contract_path)
    output_dir = settings.project_path(settings.reports.interface_coverage_dir)
    if contract_path.is_file() and tracker.executed:
        report = build_coverage_report(contract_path, tracker.executed)
        write_coverage_report(report, output_dir)


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    del session, exitstatus
    try:
        _write_interface_coverage_report()
    except Exception as exc:
        print(
            "警告：OpenAPI 操作覆盖率生成失败，不影响测试结果："
            f"{type(exc).__name__}: {exc}",
            file=sys.stderr,
        )
