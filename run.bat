@echo off
cd /d "%~dp0"
py -m pip install -q -r requirements.txt
start "" pyw "%~dp0main.py"
