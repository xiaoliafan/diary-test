"""Route-driven mock engine and responses registration."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import responses
import yaml

from mocks.handlers import diaries as diary_handlers
from mocks.state import MockDiaryState


@dataclass
class MockRequest:
    method: str
    path: str
    query: dict[str, str]
    json: Any
    path_params: dict[str, int]


@dataclass(frozen=True)
class MockResponse:
    status: int
    payload: Any


class MockEngine:
    def __init__(
        self,
        routes_path: str | Path,
        state: MockDiaryState,
    ) -> None:
        self.routes_path = Path(routes_path)
        self.state = state
        self.routes = self._load_routes()
        self.handlers = {
            "list_diaries": diary_handlers.list_diaries,
            "create_diary": diary_handlers.create_diary,
            "get_diary": diary_handlers.get_diary,
            "update_diary": diary_handlers.update_diary,
            "delete_diary": diary_handlers.delete_diary,
        }

    def handle(
        self,
        method: str,
        path: str,
        query: dict[str, str] | None = None,
        payload: Any = None,
    ) -> MockResponse:
        route, path_params = self._match(method, path)
        if route is None:
            return MockResponse(404, {"error": "接口不存在"})
        handler = self.handlers.get(route.get("handler", ""))
        if handler is None:
            return MockResponse(500, {"error": f"Mock handler 不存在：{route.get('handler')}"})
        request = MockRequest(
            method=method.upper(),
            path=path,
            query=query or {},
            json=payload,
            path_params=path_params,
        )
        status, response_payload = handler(self.state, request)
        return MockResponse(status, response_payload)

    def register_responses(
        self,
        responses_mock: responses.RequestsMock,
        base_url: str,
    ) -> None:
        base = base_url.rstrip("/")
        for route in self.routes:
            url_pattern = re.compile(re.escape(base) + _route_pattern(route["path"]))

            responses_mock.add_callback(
                method=route["method"].upper(),
                url=url_pattern,
                callback=self._responses_callback,
                content_type="application/json",
            )

    def _responses_callback(
        self,
        request: Any,
    ) -> tuple[int, dict[str, str], str]:
        parsed = urlparse(request.url)
        payload = None
        if request.body:
            try:
                payload = json.loads(request.body)
            except (TypeError, ValueError):
                payload = request.body
        response = self.handle(
            request.method,
            parsed.path,
            {key: values[-1] for key, values in parse_qs(parsed.query).items()},
            payload,
        )
        return response.status, {"Content-Type": "application/json; charset=utf-8"}, json.dumps(
            response.payload,
            ensure_ascii=False,
        )

    def _load_routes(self) -> list[dict[str, Any]]:
        with self.routes_path.open("r", encoding="utf-8") as stream:
            document = yaml.safe_load(stream) or {}
        return list(document.get("routes", []))

    def _match(
        self,
        method: str,
        path: str,
    ) -> tuple[dict[str, Any] | None, dict[str, int]]:
        for route in self.routes:
            if route["method"].upper() != method.upper():
                continue
            match = re.fullmatch(_path_regex(route["path"]), path)
            if match:
                return route, {key: int(value) for key, value in match.groupdict().items()}
        return None, {}


def _path_regex(path: str) -> str:
    escaped = re.escape(path)
    return re.sub(r"\\\{([a-zA-Z_][a-zA-Z0-9_]*)\\\}", r"(?P<\1>\\d+)", escaped)


def _route_pattern(path: str) -> str:
    return _path_regex(path) + r"(?:\?.*)?$"


def build_default_engine(project_root: Path) -> MockEngine:
    state = MockDiaryState(project_root / "testdata" / "seeds" / "diaries.yaml")
    return MockEngine(project_root / "mocks" / "routes" / "diaries.yaml", state)
