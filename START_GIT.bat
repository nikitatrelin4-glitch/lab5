@echo off
setlocal
cd /d "%~dp0"
py -3 prepare_git_and_publish.py
if errorlevel 1 echo Git setup or push needs attention.
echo.
pause
endlocal
