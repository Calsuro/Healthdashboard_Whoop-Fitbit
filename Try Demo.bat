@echo off
cd /d "%~dp0"
python -m app.run --sample --once
if errorlevel 1 pause
