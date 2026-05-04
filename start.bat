@echo off
title PlacementHub - Starting...
color 1F
cls

cd /d "%~dp0"

echo.
echo  ============================================================
echo   PlacementHub - Online Placement Information Portal
echo  ============================================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    color 4F
    echo  [ERROR] Python is not installed or not in PATH.
    echo  Download: https://www.python.org/downloads/
    echo.
    pause & exit /b 1
)

echo  [1/3] Checking dependencies...
pip show flask >nul 2>&1
if errorlevel 1 (
    echo  [2/3] Installing Flask...
    pip install flask --quiet
) else (
    echo  [2/3] Flask already installed.
)

echo  [3/3] Starting server...
echo.
echo  ============================================================
echo   URL   :  http://127.0.0.1:5000
echo   Login :  student / student123
echo            admin   / admin123
echo   Stop  :  Ctrl+C
echo  ============================================================
echo.

start "" cmd /c "timeout /t 3 /nobreak >nul && start \"\" \"http://127.0.0.1:5000\""

python app.py

echo.
echo  Server stopped.
pause
