"""Business-level API object for diary operations."""

from __future__ import annotations

from typing import Any

import requests

from api.models.requests import DiaryCreateRequest, DiaryUpdateRequest
from api.models.responses import (
    DeleteResult,
    DiaryPageResponse,
    DiaryResponse,
)
from framework.client.router import RequestRouter


class DiaryApi:
    def __init__(self, router: RequestRouter) -> None:
        self.router = router

    def list_diaries(self, **params: Any) -> requests.Response:
        return self.router.request("GET", "/api/diaries", params=params)

    def create_diary(
        self,
        submitter: str,
        content: str,
    ) -> requests.Response:
        payload = DiaryCreateRequest(submitter=submitter, content=content)
        return self.router.request("POST", "/api/diaries", json_body=payload.model_dump())

    def get_diary(self, diary_id: int) -> requests.Response:
        return self.router.request("GET", f"/api/diaries/{diary_id}")

    def update_diary(
        self,
        diary_id: int,
        submitter: str,
        content: str,
    ) -> requests.Response:
        payload = DiaryUpdateRequest(submitter=submitter, content=content)
        return self.router.request(
            "PUT",
            f"/api/diaries/{diary_id}",
            json_body=payload.model_dump(),
        )

    def delete_diary(self, diary_id: int) -> requests.Response:
        return self.router.request("DELETE", f"/api/diaries/{diary_id}")

    def parse_diary(self, response: requests.Response) -> DiaryResponse:
        response.raise_for_status()
        return DiaryResponse.model_validate(response.json())

    def parse_page(self, response: requests.Response) -> DiaryPageResponse:
        response.raise_for_status()
        return DiaryPageResponse.model_validate(response.json())

    def parse_delete(self, response: requests.Response) -> DeleteResult:
        response.raise_for_status()
        return DeleteResult.model_validate(response.json())

