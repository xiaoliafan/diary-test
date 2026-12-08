"""Layered Pydantic settings loaded from YAML and environment variables."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_PLACEHOLDER = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


class ApiSettings(BaseModel):
    base_url: str = "http://127.0.0.1:8080"
    mock_base_url: str = "http://mock.local"
    timeout_seconds: float = 10
    verify_ssl: bool = True


class UiSettings(BaseModel):
    base_url: str = "http://127.0.0.1:8080"
    browser: Literal["chromium", "firefox", "webkit"] = "chromium"
    browser_channel: str = ""
    executable_path: str = ""
    headless: bool = True
    window_width: int = 1440
    window_height: int = 1000
    timeout_seconds: float = 10


class MockSettings(BaseModel):
    host: str = "127.0.0.1"
    port: int = 18080


class ReportSettings(BaseModel):
    root: str = "reports"
    allure_dir: str = "reports/allure"
    ui_dir: str = "reports/ui"
    interface_coverage_dir: str = "reports/interface-coverage"
    contract_path: str = "contract/openapi.yaml"


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    with path.open("r", encoding="utf-8") as stream:
        data = yaml.safe_load(stream) or {}
    if not isinstance(data, dict):
        raise ValueError(f"配置文件必须是对象：{path}")
    return data


def _deep_merge(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    result = dict(base)
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


class _YamlSettingsSource:
    """Pydantic settings source for config.yaml plus the selected env file."""

    def __call__(self) -> dict[str, Any]:
        env = os.getenv("DIARY_ENV", "dev")
        base = _read_yaml(PROJECT_ROOT / "config" / "config.yaml")
        overlay = _read_yaml(PROJECT_ROOT / "config" / "env" / f"{env}.yaml")
        merged = _deep_merge(base, overlay)
        merged.setdefault("env", env)
        return _expand_environment(merged)


def _expand_environment(value: Any) -> Any:
    if isinstance(value, str):
        def replace(match: re.Match[str]) -> str:
            name = match.group(1)
            if name not in os.environ:
                raise ValueError(f"配置缺少环境变量：{name}")
            return os.environ[name]

        return ENV_PLACEHOLDER.sub(replace, value)
    if isinstance(value, list):
        return [_expand_environment(item) for item in value]
    if isinstance(value, dict):
        return {key: _expand_environment(item) for key, item in value.items()}
    return value


class DiarySettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="DIARY_",
        env_nested_delimiter="__",
        case_sensitive=False,
        extra="ignore",
    )

    env: str = "dev"
    mode: Literal["real", "mock", "hybrid"] = "real"
    api: ApiSettings = Field(default_factory=ApiSettings)
    ui: UiSettings = Field(default_factory=UiSettings)
    mock: MockSettings = Field(default_factory=MockSettings)
    reports: ReportSettings = Field(default_factory=ReportSettings)

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: Any,
        env_settings: Any,
        dotenv_settings: Any,
        file_secret_settings: Any,
    ) -> tuple[Any, ...]:
        del settings_cls, dotenv_settings
        return (init_settings, env_settings, _YamlSettingsSource(), file_secret_settings)

    @classmethod
    def load(
        cls,
        env: str | None = None,
        mode: str | None = None,
    ) -> "DiarySettings":
        values: dict[str, Any] = {}
        if env:
            values["env"] = env
        if mode:
            values["mode"] = mode
        return cls(**values)

    def project_path(self, value: str) -> Path:
        path = Path(value)
        return path if path.is_absolute() else PROJECT_ROOT / path
