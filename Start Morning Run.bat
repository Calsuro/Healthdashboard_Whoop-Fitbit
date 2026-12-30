@echo off
cd /d "%~dp0"
python -m app.run
if errorlevel 1 pause
