"""YAML case loading, validation and pytest parameter helpers."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from framework.case.schema import ApiCase, CaseFile


def load_cases(path: str | Path) -> list[ApiCase]:
    case_path = Path(path)
    with case_path.open("r", encoding="utf-8") as stream:
        raw = yaml.safe_load(stream) or {}
    return CaseFile.model_validate(raw).cases


def case_parameters(path: str | Path) -> list[pytest.ParameterSet]:
    return [
        pytest.param(case, id=case.name)
        for case in load_cases(path)
    ]

