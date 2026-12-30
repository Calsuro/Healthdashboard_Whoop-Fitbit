@echo off
cd /d "%~dp0"
python -c "import sys; sys.exit(sys.version_info < (3, 11))" 2>nul
if errorlevel 1 (
  echo Python 3.11 or newer was not found.
  echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH" in the installer.
  echo Then close this window and double-click this file again.
  pause
  exit /b 1
)
echo Installing the small packages this needs (Excel reader, safe password storage, and the optional AI coach)...
python -m pip install --user -r requirements.txt
python -m app.test_engine
if not errorlevel 1 python -m app.priorities --offer
pause
