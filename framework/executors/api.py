"""Execute validated YAML API cases through the request router."""

from __future__ import annotations

from importlib import import_module

import requests
from pydantic import BaseModel

from framework.api_coverage import tracker
from framework.assertions import assert_rules
from framework.case.schema import ApiCase
from framework.client.router import RequestRouter
from framework.context import VariableContext, extract_variables


class ApiExecutor:
    def __init__(self, router: RequestRouter) -> None:
        self.router = router

    def execute(self, case: ApiCase, context: VariableContext) -> requests.Response:
        method = context.render(case.method)
        path = context.render(case.path)
        params = context.render(case.params)
        headers = context.render(case.headers)
        body = context.render(case.json_body)

        response = self.router.request(
            method,
            path,
            params=params,
            json_body=body,
            headers=headers,
        )
        tracker.record(method, path)
        assert response.status_code == case.expected_status, (
            f"{case.name}: 期望状态码 {case.expected_status}，实际 {response.status_code}，"
            f"响应={response.text}"
        )
        payload = response.json()
        if case.response_model:
            self._validate_response_model(payload, case.response_model)
        extract_variables(payload, case.extract, context)
        assert_rules(payload, case.assertions, context)
        return response

    @staticmethod
    def _validate_response_model(payload: object, model_path: str) -> None:
        module_name, class_name = model_path.rsplit(".", 1)
        model = getattr(import_module(module_name), class_name)
        if not issubclass(model, BaseModel):
            raise TypeError(f"响应模型必须继承 Pydantic BaseModel：{model_path}")
        model.model_validate(payload)
