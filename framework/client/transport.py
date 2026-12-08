"""requests.Session based transport with optional Allure attachments."""

from __future__ import annotations

import json
from typing import Any
from urllib.parse import urljoin

import allure
import requests


class HttpTransport:
    def __init__(
        self,
        base_url: str,
        timeout_seconds: float = 10,
        verify_ssl: bool = True,
    ) -> None:
        self.base_url = base_url.rstrip("/") + "/"
        self.timeout_seconds = timeout_seconds
        self.verify_ssl = verify_ssl
        self.session = requests.Session()

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any = None,
        headers: dict[str, str] | None = None,
    ) -> requests.Response:
        url = urljoin(self.base_url, path.lstrip("/"))
        request_headers = {"Accept": "application/json"}
        request_headers.update(headers or {})
        response = self.session.request(
            method=method.upper(),
            url=url,
            params=params,
            json=json_body,
            headers=request_headers,
            timeout=self.timeout_seconds,
            verify=self.verify_ssl,
        )
        self._attach_exchange(method, url, response, request_headers, json_body)
        return response

    def close(self) -> None:
        self.session.close()

    def _attach_exchange(
        self,
        method: str,
        url: str,
        response: requests.Response,
        headers: dict[str, str],
        json_body: Any,
    ) -> None:
        request_dump = {
            "method": method.upper(),
            "url": url,
            "headers": headers,
            "json": json_body,
        }
        response_dump = {
            "status_code": response.status_code,
            "headers": dict(response.headers),
            "body": _response_body(response),
        }
        allure.attach(
            json.dumps(request_dump, ensure_ascii=False, indent=2, default=str),
            name="request",
            attachment_type=allure.attachment_type.JSON,
        )
        allure.attach(
            json.dumps(response_dump, ensure_ascii=False, indent=2, default=str),
            name="response",
            attachment_type=allure.attachment_type.JSON,
        )


def _response_body(response: requests.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return response.text

