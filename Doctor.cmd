@echo off
cd /d "%~dp0"
python -I setup_studio.py --doctor
if errorlevel 1 (pause & exit /b 1)
pause
