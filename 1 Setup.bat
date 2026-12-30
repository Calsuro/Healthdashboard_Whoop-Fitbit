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
echo Installing the two small packages this needs (Excel reader, safe password storage)...
python -m pip install --user -r requirements.txt
echo.
echo Adding the optional Claude package (only needed if Claude will be your AI coach)...
python -m pip install --user --quiet --disable-pip-version-check anthropic 2>nul
if errorlevel 1 (
  echo   It could not be added on this computer. Everything else works.
  echo   If you want Claude as your coach, see "If the Claude package will not install" in README.md.
)
python -m app.test_engine
if errorlevel 1 goto done
python -m app.priorities --offer
python -m app.look --offer
:done
pause
