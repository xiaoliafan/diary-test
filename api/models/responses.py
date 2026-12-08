"""Diary response models matching contract/openapi.yaml."""

from __future__ import annotations

from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field


class DiaryResponse(BaseModel):
    OPENAPI_SCHEMA_NAME: ClassVar[str] = "Diary"

    model_config = ConfigDict(populate_by_name=True)

    id: int
    submitter: str
    content: str
    submit_time: int = Field(alias="submitTime")
    modify_time: int = Field(alias="modifyTime")


class DiaryPageResponse(BaseModel):
    OPENAPI_SCHEMA_NAME: ClassVar[str] = "DiaryPage"

    total: int
    page: int
    page_size: int = Field(alias="pageSize")
    items: list[DiaryResponse]


class DeleteResult(BaseModel):
    OPENAPI_SCHEMA_NAME: ClassVar[str] = "DeleteResult"

    ok: bool


class ErrorResponse(BaseModel):
    OPENAPI_SCHEMA_NAME: ClassVar[str] = "Error"

    error: str
