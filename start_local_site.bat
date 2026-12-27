@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 scripts\serve_site.py %*
) else (
  python scripts\serve_site.py %*
)
echo.
echo Site stopped. Press any key to close...
pause >nul
