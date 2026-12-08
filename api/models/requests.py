"""Diary request models."""

from __future__ import annotations

from typing import ClassVar

from pydantic import BaseModel, Field


class DiaryCreateRequest(BaseModel):
    OPENAPI_SCHEMA_NAME: ClassVar[str] = "DiaryInput"

    submitter: str = Field(min_length=1)
    content: str = Field(min_length=1)


class DiaryUpdateRequest(DiaryCreateRequest):
    pass
