#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
printf '%s\n' '========================================' '  网站日志分析与页面关联推荐系统' '========================================'
if ! command -v python3 >/dev/null 2>&1; then
  printf '%s\n' '请先安装 Python 3.9 或以上版本。'
  exit 1
fi
if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)'; then
  printf '%s\n' '当前 Python 版本过低，请安装 Python 3.9 或以上版本。'
  exit 1
fi
if [ -x .venv/bin/python ] && .venv/bin/python -c 'import pyarrow' >/dev/null 2>&1; then
  PYTHON=.venv/bin/python
elif python3 -c 'import pyarrow' >/dev/null 2>&1; then
  PYTHON=python3
else
  printf '%s\n' '首次运行：正在创建项目环境并安装 PyArrow，请保持网络连接。'
  python3 -m venv .venv
  .venv/bin/python -m pip install -r requirements.txt
  PYTHON=.venv/bin/python
fi
printf '%s\n' '系统启动后将自动打开浏览器；关闭请回到此窗口按 Control+C。'
"$PYTHON" src/serve.py --port 8080 --open
