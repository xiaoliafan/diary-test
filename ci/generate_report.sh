#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"

OUTPUT_DIR=${1:-reports/allure-report}

if ! command -v allure >/dev/null 2>&1; then
    echo "未找到 Allure CLI，请先安装：brew install allure" >&2
    exit 127
fi

set --
for source in reports/allure/api reports/allure/ui; do
    if [ -d "$source" ] && find "$source" -maxdepth 1 -name '*-result.json' -print -quit | grep -q .; then
        set -- "$@" "$source"
    fi
done

if [ "$#" -eq 0 ]; then
    echo "未找到 Allure 原始结果，请先运行 API 或 UI 测试。" >&2
    exit 1
fi

allure generate "$@" -o "$OUTPUT_DIR" --clean
echo "HTML 报告已生成：$ROOT/$OUTPUT_DIR/index.html"
