@echo off
setlocal
set "SKOPJE_ATLAS_PILOT="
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

".venv\Scripts\python.exe" -m tools.library_rtx
if errorlevel 1 pause
