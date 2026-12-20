@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "APP_PY=%LOCALAPPDATA%\CfdPaperBrowser\venv\Scripts\python.exe"
if exist "%APP_PY%" goto venv
where py.exe >nul 2>nul
if errorlevel 1 goto systempython
py -3 -I -B pku_local.py --direct
goto check
:systempython
python -I -B pku_local.py --direct
goto check
:venv
"%APP_PY%" -I -B pku_local.py --direct
:check
if not errorlevel 1 exit /b 0
echo Check Python 3.10+, Firefox or Edge. You can also open pku_check.html in your usual browser.
pause
exit /b 1
