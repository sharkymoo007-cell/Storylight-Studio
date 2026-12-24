@echo off
cd /d "%~dp0"
python -I setup_studio.py --launch
if errorlevel 1 (pause & exit /b 1)
