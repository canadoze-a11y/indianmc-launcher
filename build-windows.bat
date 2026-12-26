@echo off
REM Build IndianMC-Launcher.exe (run on Windows, Python 3.10+ from python.org, tick "Add to PATH")
cd /d %~dp0
py -3 --version || (echo Install Python from https://www.python.org/downloads/ & pause & exit /b 1)
py -3 -m pip install --upgrade pyinstaller pillow || goto :err
py -3 -m PyInstaller --noconfirm --clean IndianMC-Launcher.spec || goto :err
echo.
echo DONE: dist\IndianMC-Launcher.exe
echo Double-click it. No Python needed for players.
pause
exit /b 0
:err
echo BUILD FAILED - see errors above.
pause
exit /b 1
