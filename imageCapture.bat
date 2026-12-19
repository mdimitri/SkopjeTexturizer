@echo off
setlocal
cd /d "%~dp0"

set "PYTHONHOME="
set "PYTHONPATH="
rem Reload this file after setup in case an update replaced it.
if not defined SKOPJE_LAUNCH_CHECKED (
    powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "tools\setup_windows.ps1" -App %~n0
    if errorlevel 1 (
        echo Check the error above, then double-click the launcher to retry.
        pause
        exit /b 1
    )
    set "SKOPJE_LAUNCH_CHECKED=1"
    "%~nx0"
)
set "SKOPJE_LAUNCH_CHECKED="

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
