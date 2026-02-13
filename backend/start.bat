@echo off
chcp 65001 >nul
echo ========================================
echo 启动后端服务 - 华为路由器配置生成工具
echo ========================================
echo.

cd /d %~dp0

echo 正在启动 FastAPI 后端服务...
echo 服务地址: http://localhost:8000
echo API 文档: http://localhost:8000/docs
echo.

python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
