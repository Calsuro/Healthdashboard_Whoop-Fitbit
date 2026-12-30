@echo off
cd /d "%~dp0"
echo This makes Windows start the morning run by itself every day.
echo Your computer has to be switched on and awake at that time.
echo.
set /p T=What time each day? Use 24-hour time, for example 06:45, then press Enter:
schtasks /Create /F /SC DAILY /ST %T% /TN "Recovery Dashboard" /TR "\"%~dp0Start Morning Run.bat\""
if errorlevel 1 (
  echo.
  echo That didn't work. Check the time looks like 06:45 and try again.
) else (
  echo.
  echo Done. To stop it later, run this in a terminal:  schtasks /Delete /TN "Recovery Dashboard" /F
)
pause
