@echo off
cd /d "%~dp0"
echo ========================================
echo  Build game for Web (play on iOS Safari)
echo ========================================
echo.

echo Installing pygbag...
python -m pip install pygbag --quiet
if errorlevel 1 (
    echo Failed to install pygbag.
    pause
    exit /b 1
)

echo.
echo Starting Pygbag. In the browser that opens:
echo   - You can play the game (works on iPhone/iPad if you open the same URL in Safari).
echo   - To get a shareable link: use the URL shown (localhost for testing, or deploy to itch.io).
echo.
echo To deploy for iOS users: upload the build to itch.io as HTML5, or use GitHub Pages.
echo See DISTRIBUTE_IOS.txt for details.
echo.
python -m pygbag .

pause
