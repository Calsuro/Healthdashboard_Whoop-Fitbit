@echo off
cd /d "%~dp0"
python -m app.run --reply --no-open
pause
