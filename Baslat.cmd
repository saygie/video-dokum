@echo off
cd /d "%~dp0"
if not defined DOKUM_PORT set DOKUM_PORT=18743
start "" "http://127.0.0.1:%DOKUM_PORT%"
if exist ".venv\Scripts\python.exe" (
 ".venv\Scripts\python.exe" app.py
) else (
 python app.py
)
pause
