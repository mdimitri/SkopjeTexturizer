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
echo Starting SkopjeTexturizer Studio on http://localhost:8000 ...
start "" /b powershell.exe -NoProfile -WindowStyle Hidden -Command "$deadline = (Get-Date).AddSeconds(90); while ((Get-Date) -lt $deadline) { if (Test-NetConnection 127.0.0.1 -Port 8000 -InformationLevel Quiet) { Start-Process 'http://localhost:8000'; exit }; Start-Sleep -Milliseconds 500 }"
".venv\Scripts\python.exe" run.py
set "APP_EXIT_CODE=%ERRORLEVEL%"
echo.
echo SkopjeTexturizer stopped.
pause
exit /b %APP_EXIT_CODE%

:setup_failed
echo.
echo Setup failed. Check the error above, then press any key to close.
pause
exit /b 1
