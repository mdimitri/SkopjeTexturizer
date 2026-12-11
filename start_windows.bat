@echo off
setlocal
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo Python 3.10 or newer is required. Install Python and enable Add to PATH.
    pause
    exit /b 1
)
python --version

if not exist ".venv\Scripts\python.exe" (
    echo Creating Python virtual environment...
    python -m venv .venv
    if errorlevel 1 goto setup_failed
)

echo Updating pip...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto setup_failed

echo Installing project requirements...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto setup_failed

echo Google Chrome must be installed for Street View capture.
powershell.exe -NoProfile -Command "if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) { exit 1 }"
if errorlevel 1 (
    echo Port 8000 is already in use. Close the existing SkopjeTexturizer backend window, then start this file again.
    echo Your current browser may be connected to an older backend.
    pause
    exit /b 1
)
echo Starting SkopjeTexturizer backend in its own Command Prompt...
start "SkopjeTexturizer Backend" cmd /c "set SKOPJE_EXIT_WHEN_UNUSED=1&& "%~dp0.venv\Scripts\python.exe" "%~dp0run.py""
start "" /b powershell.exe -NoProfile -WindowStyle Hidden -Command "$deadline = (Get-Date).AddSeconds(90); while ((Get-Date) -lt $deadline) { if (Test-NetConnection 127.0.0.1 -Port 8000 -InformationLevel Quiet) { Start-Process 'http://localhost:8000'; exit }; Start-Sleep -Milliseconds 500 }"
echo.
echo The backend stays in the "SkopjeTexturizer Backend" Command Prompt.
echo Press Ctrl+C in that window to stop the backend. Closing the browser does not stop it.
exit /b 0

:setup_failed
echo.
echo Setup failed. Check the error above, then press any key to close.
pause
exit /b 1
