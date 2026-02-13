@echo off
chcp 65001 >nul
echo ========================================
echo 启动前端服务 - 华为路由器配置生成工具
echo ========================================
echo.

cd /d %~dp0

echo 正在启动 Vue 3 前端服务...
echo 服务地址: http://localhost:5173
echo.

npm run dev
