
@echo off
title Scam Map Startup

set "ROOT=%~dp0"

echo Starting Scam Map Backend...

start "Scam Map Backend" cmd /k "cd /d ""%ROOT%"" && ""%ROOT%backend\.venv\Scripts\python.exe"" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload"

echo Starting Scam Map Frontend...

start "Scam Map Frontend" cmd /k "cd /d ""%ROOT%frontend"" && set ""PATH=C:\Users\abhir\.local\node;%%PATH%%"" && npm run dev"

echo.
echo Both servers are starting!
echo Frontend: http://localhost:5173/
echo Backend: http://127.0.0.1:8000/docs

timeout /t 3 >nul
start http://localhost:5173/

pause
