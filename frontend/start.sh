#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "========================================"
echo "启动前端服务 - 华为路由器配置生成工具"
echo "========================================"
echo "服务地址: http://localhost:5173"
echo

npm run dev
