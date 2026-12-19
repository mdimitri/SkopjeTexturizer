@echo off
setlocal
set "SKOPJE_ATLAS_PILOT="
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run start_windows.bat once to install the project dependencies.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m tools.library_rtx
if errorlevel 1 pause
