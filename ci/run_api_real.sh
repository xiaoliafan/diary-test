#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"
PYTHON="$ROOT/.venv/bin/python"
if [ ! -x "$PYTHON" ]; then
    PYTHON=python
fi
ENV_NAME=${DIARY_ENV:-dev}
BASE_URL=${DIARY_BASE_URL:-http://127.0.0.1:8080}
exec "$PYTHON" -m pytest tests/api tests/test_assertions.py tests/test_contract_sync.py \
    --env "$ENV_NAME" --mode real --base-url "$BASE_URL" \
    --alluredir=reports/allure/api --clean-alluredir "$@"
