"""real / mock / hybrid routing for API traffic."""

from __future__ import annotations

from typing import Any, Literal

import requests

from framework.api_coverage import tracker
from framework.client.transport import HttpTransport

Mode = Literal["real", "mock", "hybrid"]


class RequestRouter:
    def __init__(
        self,
        mode: Mode,
        real: HttpTransport,
        mock: HttpTransport,
        mock_path_prefixes: tuple[str, ...] = ("/api/",),
        track_coverage: bool = False,
    ) -> None:
        self.mode = mode
        self.real = real
        self.mock = mock
        self.mock_path_prefixes = mock_path_prefixes
        self.track_coverage = track_coverage

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any = None,
        headers: dict[str, str] | None = None,
    ) -> requests.Response:
        transport = self._transport_for(path)
        response = transport.request(
            method,
            path,
            params=params,
            json_body=json_body,
            headers=headers,
        )
        if self.track_coverage and path.startswith("/api/"):
            tracker.record(method, path)
        return response

    def _transport_for(self, path: str) -> HttpTransport:
        if self.mode == "real":
            return self.real
        if self.mode == "mock":
            return self.mock
        return self.mock if path.startswith(self.mock_path_prefixes) else self.real

    def close(self) -> None:
        self.real.close()
        self.mock.close()
