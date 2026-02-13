#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "========================================"
echo "华为 NE40E 路由器配置生成工具"
echo "========================================"
echo

cleanup() {
  jobs -p | xargs -r kill >/dev/null 2>&1 || true
}
trap cleanup EXIT

echo "[1/2] 启动后端服务..."
(cd "$ROOT_DIR/backend" && python3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000) &

sleep 2

echo "[2/2] 启动前端服务..."
(cd "$ROOT_DIR/frontend" && npm run dev) &

echo
echo "后端服务: http://localhost:8000"
echo "API 文档: http://localhost:8000/docs"
echo "前端应用: http://localhost:5173"
echo
echo "按 Ctrl+C 停止服务"

wait
