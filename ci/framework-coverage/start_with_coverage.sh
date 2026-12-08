#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
cd "$ROOT"
mkdir -p reports/framework-coverage
COVERAGE="$ROOT/.venv/bin/coverage"
if [ ! -x "$COVERAGE" ]; then
    COVERAGE=coverage
fi
exec "$COVERAGE" run --parallel-mode --source=api,framework,mocks,ui \
    -m pytest tests/api --env dev --mode mock "$@"
