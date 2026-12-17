@echo off
chcp 65001 >nul
cd /d "%~dp0"
title TK Studio Launcher

set "PYTHON_EXE=python"
if exist "%~dp0.venv\Scripts\python.exe" (
    set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"
)

if not exist "%~dp0run_studio\__main__.py" (
    echo [TK Studio] Chua co ma nguon run_studio. Hay chay /speckit.implement cho Feature 001 truoc.
    pause
    exit /b 1
)

echo [TK Studio] Dang khoi dong Desktop Launcher...
"%PYTHON_EXE%" -m run_studio
if errorlevel 1 (
    echo.
    echo [TK Studio] Ung dung dung lai voi ma loi %ERRORLEVEL%.
    pause
)
