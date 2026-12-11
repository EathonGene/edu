@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py tools\build_site.py
) else (
  python tools\build_site.py
)
echo.
pause
