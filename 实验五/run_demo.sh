#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PYTHON=python3
if [ -x .venv/bin/python ] && .venv/bin/python -c 'import pyarrow' >/dev/null 2>&1; then PYTHON=.venv/bin/python; fi
if ! "$PYTHON" -c 'import pyarrow' >/dev/null 2>&1; then
  printf '%s\n' '请先双击“启动.command”，或在项目环境中安装 requirements.txt。' >&2
  exit 1
fi
"$PYTHON" src/analyze.py --input data/access_demo.log.gz
printf '\n%s\n' '演示数据分析完成。'
