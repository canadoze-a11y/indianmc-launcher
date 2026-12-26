@echo off
REM Install IndianMC Launcher for current user + Desktop/Start shortcuts (no admin)
set DEST=%LOCALAPPDATA%\IndianMCLauncher
mkdir "%DEST%" 2>nul
if exist "%~dp0IndianMC-Launcher.exe" (copy /y "%~dp0IndianMC-Launcher.exe" "%DEST%\" >nul) else if exist "%~dp0dist\IndianMC-Launcher.exe" (copy /y "%~dp0dist\IndianMC-Launcher.exe" "%DEST%\" >nul) else (echo IndianMC-Launcher.exe not found - run build-windows.bat first & pause & exit /b 1)
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\IndianMC Launcher.lnk');$s.TargetPath='%DEST%\IndianMC-Launcher.exe';$s.WorkingDirectory='%DEST%';$s.Save();$s2=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Programs')+'\IndianMC Launcher.lnk');$s2.TargetPath='%DEST%\IndianMC-Launcher.exe';$s2.WorkingDirectory='%DEST%';$s2.Save()"
echo Installed. Desktop shortcut created.
start "" "%DEST%\IndianMC-Launcher.exe"
