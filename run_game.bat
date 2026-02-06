@echo off
cd /d "%~dp0"
echo Starting Fuenf Nights at Schuchters...
python main.py
if errorlevel 1 (
    echo.
    echo Something went wrong. Check the message above.
    pause
)
