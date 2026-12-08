#!/bin/sh
set -eu

# CI 预留入口：MotoTest 的 JaCoCo agent 由 Java 后端构建提供。
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
MOTO_ROOT=$(CDPATH= cd -- "$ROOT/.." && pwd)
AGENT_JAR=${JACOCO_AGENT_JAR:-"$MOTO_ROOT/target/jacoco/jacocoagent.jar"}
APP_JAR=${DIARY_APP_JAR:-"$MOTO_ROOT/target/diary-platform-1.0.0.jar"}

if [ ! -f "$AGENT_JAR" ] || [ ! -f "$APP_JAR" ]; then
    echo "缺少 JaCoCo agent 或后端 jar，请先在 MotoTest 根目录执行：mvn package" >&2
    exit 1
fi

exec java \
    "-javaagent:$AGENT_JAR=destfile=$ROOT/reports/code-coverage/java/jacoco.exec,append=false" \
    -jar "$APP_JAR"

