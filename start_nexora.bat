@echo off
TITLE Nexora AI Workspace Launcher
COLOR 0B

echo =========================================
echo       STARTING NEXORA AI WORKSPACE
echo =========================================
echo.

echo [1/3] Booting Python AI Backend...
start "Nexora API Server" cmd /k "call .venv\Scripts\activate.bat && uvicorn main:app --reload"

echo [2/3] Booting Frontend UI Server...
:: Now it activates your local Python environment before starting the server!
start "Nexora UI Server" cmd /k "call .venv\Scripts\activate.bat && python -m http.server 3000"

:: Give the servers 3 seconds to fully wake up
timeout /t 3 /nobreak > NUL

echo [3/3] Launching Futuristic UI...
start http://localhost:3000

exit