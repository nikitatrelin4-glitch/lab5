@echo off
setlocal
cd /d "%~dp0"
py -3 run_complete_checks.py
if errorlevel 1 echo Checks finished with errors. See artifacts folder.
echo.
pause
endlocal
