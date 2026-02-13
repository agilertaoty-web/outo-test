@echo off
chcp 65001 >nul
echo ========================================
echo 华为 NE40E 路由器配置生成工具
echo ========================================
echo.
echo 正在启动后端和前端服务...
echo.

cd /d %~dp0

echo [1/2] 启动后端服务...
start "后端服务 - Port 8000" cmd /k "cd backend && python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"

timeout /t 3 /nobreak >nul

echo [2/2] 启动前端服务...
start "前端服务 - Port 5173" cmd /k "cd frontend && npm run dev"

timeout /t 3 /nobreak >nul

echo.
echo ========================================
echo 服务启动完成！
echo ========================================
echo.
echo 后端服务: http://localhost:8000
echo API 文档: http://localhost:8000/docs
echo 前端应用: http://localhost:5173
echo.
echo 按任意键打开前端应用...
pause >nul

start http://localhost:5173

exit
