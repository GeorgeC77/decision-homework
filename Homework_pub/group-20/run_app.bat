@echo off
chcp 65001 >nul
cd /d "%~dp0"
python "%~dp0app_enhanced.py"
pause
