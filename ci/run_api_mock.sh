#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"
PYTHON="$ROOT/.venv/bin/python"
if [ ! -x "$PYTHON" ]; then
    PYTHON=python
fi
ENV_NAME=${DIARY_ENV:-dev}
exec "$PYTHON" -m pytest tests/api tests/test_assertions.py tests/test_contract_sync.py \
    --env "$ENV_NAME" --mode mock \
    --alluredir=reports/allure/api --clean-alluredir "$@"
