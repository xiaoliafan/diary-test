#!/bin/sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
MOTO_ROOT=$(CDPATH= cd -- "$ROOT/.." && pwd)
mkdir -p "$ROOT/reports/code-coverage/java"
cd "$MOTO_ROOT"
exec mvn -q org.jacoco:jacoco-maven-plugin:0.8.15:report

