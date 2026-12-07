@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating Python virtual environment...
    python -m venv .venv
)

echo Installing/updating dependencies...
.venv\Scripts\pip install -r requirements.txt

echo Starting SkopjeTexturizer Studio on http://localhost:8000 ...
start "" "http://localhost:8000"
.venv\Scripts\python run.py --data-dir "D:\SkopjeTexturizer\points_skopje_height_10k"
pause
