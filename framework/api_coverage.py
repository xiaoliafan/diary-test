"""OpenAPI operation coverage tracking."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}


@dataclass(frozen=True)
class Operation:
    method: str
    path: str
    operation_id: str

    @property
    def key(self) -> str:
        return f"{self.method.upper()} {self.path}"


def load_openapi_operations(path: Path) -> list[Operation]:
    with path.open("r", encoding="utf-8") as stream:
        document = yaml.safe_load(stream) or {}
    operations: list[Operation] = []
    for route, methods in (document.get("paths") or {}).items():
        for method, detail in (methods or {}).items():
            if method.lower() not in HTTP_METHODS:
                continue
            operation_id = (detail or {}).get("operationId") or f"{method}_{route}"
            operations.append(Operation(method.lower(), route, operation_id))
    return sorted(operations, key=lambda item: (item.path, item.method))


@dataclass
class CoverageTracker:
    _executed: set[str] = field(default_factory=set)

    def record(self, method: str, path: str) -> None:
        normalized = _normalize_path(path)
        self._executed.add(f"{method.upper()} {normalized}")

    @property
    def executed(self) -> set[str]:
        return set(self._executed)


def _normalize_path(path: str) -> str:
    parts = []
    for part in path.split("?")[0].strip("/").split("/"):
        parts.append("{id}" if part.isdigit() else part)
    return "/" + "/".join(parts)


def build_coverage_report(contract_path: Path, executed: set[str]) -> dict[str, Any]:
    operations = load_openapi_operations(contract_path)
    covered = [operation.key for operation in operations if operation.key in executed]
    uncovered = [operation.key for operation in operations if operation.key not in executed]
    total = len(operations)
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "contract": str(contract_path),
        "total": total,
        "covered": len(covered),
        "percent": round(len(covered) * 100 / total, 2) if total else 0.0,
        "operations": [
            {
                "method": operation.method.upper(),
                "path": operation.path,
                "operationId": operation.operation_id,
                "covered": operation.key in executed,
            }
            for operation in operations
        ],
        "uncovered": uncovered,
    }


def write_coverage_report(report: dict[str, Any], output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "openapi-operation-coverage.json"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    text_path = output_dir / "openapi-operation-coverage.txt"
    lines = [
        f"OpenAPI operation coverage: {report['covered']}/{report['total']} ({report['percent']}%)",
        "",
    ]
    for operation in report["operations"]:
        status = "COVERED" if operation["covered"] else "MISSING"
        lines.append(f"[{status}] {operation['method']} {operation['path']} ({operation['operationId']})")
    text_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return json_path


tracker = CoverageTracker()

