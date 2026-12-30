@echo off
cd /d "%~dp0"
echo Installing the small packages this needs (Excel reader, safe password storage, and the optional AI coach)...
python -m pip install --user -r requirements.txt
python -m app.test_engine
pause
