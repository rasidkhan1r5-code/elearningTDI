@echo off
title E-Learning Platform Server
echo ===================================================
echo   Starting E-Learning Platform...
echo ===================================================

:: Check if virtual environment exists locally and activate it
if exist .venv\Scripts\activate.bat (
    echo [INFO] Activating virtual environment (.venv)...
    call .venv\Scripts\activate.bat
) else if exist venv\Scripts\activate.bat (
    echo [INFO] Activating virtual environment (venv)...
    call venv\Scripts\activate.bat
)

:: Run the application
echo [INFO] Running main.py...
python main.py

if %ERRORLEVEL% neq 0 (
    echo.
    echo [ERROR] The server stopped or failed to start with code %ERRORLEVEL%.
    pause
)
