"""Small wait helper shared by executors."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def wait_until(
    predicate: Callable[[], T],
    timeout_seconds: float = 10,
    interval_seconds: float = 0.2,
    message: str = "等待条件超时",
) -> T:
    deadline = time.monotonic() + timeout_seconds
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            result = predicate()
            if result:
                return result
        except Exception as exc:
            last_error = exc
        time.sleep(interval_seconds)
    if last_error:
        raise TimeoutError(message) from last_error
    raise TimeoutError(message)

