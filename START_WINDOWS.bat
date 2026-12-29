@echo off
cd /d "%~dp0"
echo Starting SWES Sales Assistant. Open http://127.0.0.1:8000
start "" http://127.0.0.1:8000
python app.py
pause
