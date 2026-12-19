@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "ENV_DIR=%LOCALAPPDATA%\CfdPaperBrowser\venv"
set "PY=%ENV_DIR%\Scripts\python.exe"
if exist "%PY%" goto packages
where py >nul 2>nul
if errorlevel 1 goto pythonpath
py -3 -m venv "%ENV_DIR%" || goto failed
goto packages
:pythonpath
python -m venv "%ENV_DIR%" || goto failed
:packages
"%PY%" -c "import sys; sys.exit(sys.version_info[:2] < (3,10))" || goto failed
"%PY%" -c "import playwright.sync_api,pypdf" >nul 2>nul
if not errorlevel 1 goto launch
"%PY%" -m pip install -r requirements.txt || goto failed
:launch
if /i "%~1"=="test" goto test
"%PY%" -B paper.py gui
if errorlevel 1 goto failed
exit /b 0
:test
"%PY%" -B -m unittest discover -v
if errorlevel 1 goto failed
exit /b 0
:failed
echo Check Python 3.10+, network for pip, and Microsoft Edge or Chrome.
pause
exit /b 1
