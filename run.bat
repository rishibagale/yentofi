@echo off
setlocal

if exist ".venv\Scripts\python.exe" (
    set "PY_EXE=.venv\Scripts\python.exe"
) else (
    set "PY_EXE=python"
)

"%PY_EXE%" -c "import streamlit" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Yentofi dependencies are not installed in "%PY_EXE%".
    echo Run: powershell -ExecutionPolicy Bypass -File install.ps1
    pause
    exit /b 1
)

echo Starting Yentofi Web UI...
"%PY_EXE%" -m streamlit run app.py
if errorlevel 1 (
    echo [ERROR] Streamlit exited with an error.
    pause
    exit /b 1
)
