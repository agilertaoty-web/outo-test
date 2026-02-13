#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "========================================"
echo "启动后端服务 - 华为路由器配置生成工具"
echo "========================================"
echo "服务地址: http://localhost:8000"
echo "API 文档: http://localhost:8000/docs"
echo

python3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
