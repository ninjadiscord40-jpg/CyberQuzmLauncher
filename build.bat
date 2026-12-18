@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Installing requirements...
py -m pip install -r requirements.txt
if errorlevel 1 goto :error

echo Refreshing version.json...
py make_release.py --refresh
if errorlevel 1 goto :error

echo Building exe...
py -m PyInstaller --noconsole --onefile --clean --uac-admin ^
  --name CyberQuzmLauncher ^
  --icon=icon.ico ^
  --add-data "app;app" ^
  main.py
if errorlevel 1 goto :error

echo.
echo Done. The exe is in the dist folder.
pause
exit /b 0

:error
echo.
echo [ERROR] Build failed. Make sure Python (py launcher) is installed and in PATH.
pause
exit /b 1
