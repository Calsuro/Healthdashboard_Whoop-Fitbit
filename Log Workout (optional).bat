@echo off
cd /d "%~dp0"
python -m app.log
if errorlevel 1 pause
