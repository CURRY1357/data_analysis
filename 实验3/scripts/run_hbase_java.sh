#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if ! command -v hbase >/dev/null 2>&1; then
  echo 'ERROR: hbase executable not found (HBase installation needed).' >&2; exit 1
fi
mkdir -p "$ROOT/build"
CP="$(hbase classpath)"
javac -encoding UTF-8 -cp "$CP" -d "$ROOT/build" "$ROOT/hbase/HBaseLab.java"
java -cp "$ROOT/build:$CP" HBaseLab "${@:-demo}"
