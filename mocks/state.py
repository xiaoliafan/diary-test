"""Thread-safe in-memory state for stateful diary mocks."""

from __future__ import annotations

import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass
class DiaryRecord:
    id: int
    submitter: str
    content: str
    submitTime: int
    modifyTime: int

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


class MockDiaryState:
    def __init__(self, seed_path: str | Path | None = None) -> None:
        self._lock = threading.RLock()
        self._next_id = 1
        self._items: list[DiaryRecord] = []
        if seed_path:
            self._load_seed(Path(seed_path))

    def list(
        self,
        *,
        page: int = 1,
        page_size: int = 10,
        submitter: str | None = None,
        content: str | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            items = list(self._items)
        if submitter:
            items = [item for item in items if submitter in item.submitter]
        if content:
            items = [item for item in items if content in item.content]
        items.sort(key=lambda item: (item.submitTime, item.id), reverse=True)
        total = len(items)
        start = (page - 1) * page_size
        return {
            "total": total,
            "page": page,
            "pageSize": page_size,
            "items": [item.as_dict() for item in items[start:start + page_size]],
        }

    def get(self, diary_id: int) -> DiaryRecord | None:
        with self._lock:
            return next((item for item in self._items if item.id == diary_id), None)

    def create(self, submitter: str, content: str) -> DiaryRecord:
        now = int(time.time() * 1000)
        with self._lock:
            record = DiaryRecord(self._next_id, submitter, content, now, now)
            self._next_id += 1
            self._items.append(record)
            return record

    def update(self, diary_id: int, submitter: str, content: str) -> DiaryRecord | None:
        with self._lock:
            for index, item in enumerate(self._items):
                if item.id == diary_id:
                    updated = DiaryRecord(
                        id=item.id,
                        submitter=submitter,
                        content=content,
                        submitTime=item.submitTime,
                        modifyTime=int(time.time() * 1000),
                    )
                    self._items[index] = updated
                    return updated
        return None

    def delete(self, diary_id: int) -> bool:
        with self._lock:
            before = len(self._items)
            self._items = [item for item in self._items if item.id != diary_id]
            return len(self._items) != before

    def _load_seed(self, path: Path) -> None:
        if not path.is_file():
            return
        with path.open("r", encoding="utf-8") as stream:
            document = yaml.safe_load(stream) or {}
        for entry in document.get("diaries", []):
            self.create(entry["submitter"], entry["content"])

