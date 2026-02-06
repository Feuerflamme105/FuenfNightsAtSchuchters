@echo off
cd /d "%~dp0"
echo ========================================
echo  Building Fuenf Nights at Schuchters
echo ========================================
echo.

echo Installing dependencies...
python -m pip install pygame pyinstaller --quiet
if errorlevel 1 (
    echo Failed to install dependencies.
    pause
    exit /b 1
)

echo.
echo Building the game (this may take a minute)...
python -m PyInstaller --onedir --name "FuenfNightsAtSchuchters" --windowed --noconfirm main.py
if errorlevel 1 (
    echo Build failed.
    pause
    exit /b 1
)

echo.
echo Copying assets and instructions...
if not exist "dist\FuenfNightsAtSchuchters\assets" mkdir "dist\FuenfNightsAtSchuchters\assets"
xcopy "assets\*" "dist\FuenfNightsAtSchuchters\assets\" /E /I /Y /Q >nul
if exist "HOW_TO_PLAY.txt" copy "HOW_TO_PLAY.txt" "dist\FuenfNightsAtSchuchters\" >nul

echo.
echo ========================================
echo  Build complete!
echo ========================================
echo.
echo Game folder:  dist\FuenfNightsAtSchuchters\
echo.
echo To share with friends (they do NOT need Python):
echo   1. Zip the ENTIRE folder "FuenfNightsAtSchuchters" from dist\
echo   2. Send the zip (e.g. via Discord, Google Drive, etc.)
echo   3. They unzip and double-click FuenfNightsAtSchuchters.exe
echo   4. Keep the assets folder next to the exe (do not delete it)
echo.
pause
