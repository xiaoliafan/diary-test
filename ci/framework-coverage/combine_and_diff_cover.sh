#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
cd "$ROOT"
mkdir -p reports/framework-coverage
COVERAGE="$ROOT/.venv/bin/coverage"
DIFF_COVER="$ROOT/.venv/bin/diff-cover"
if [ ! -x "$COVERAGE" ]; then
    COVERAGE=coverage
fi
if [ ! -x "$DIFF_COVER" ]; then
    DIFF_COVER=diff-cover
fi
"$COVERAGE" combine
"$COVERAGE" xml -o reports/framework-coverage/coverage.xml
"$COVERAGE" html -d reports/framework-coverage/html
"$DIFF_COVER" reports/framework-coverage/coverage.xml \
    --html-report reports/framework-coverage/diff-cover.html
