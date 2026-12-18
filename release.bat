@echo off
chcp 65001 >nul
cd /d "%~dp0"
py make_release.py
echo.
pause
