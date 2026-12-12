@echo off
setlocal
set "PYTHONUTF8=1"
python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if errorlevel 1 goto try_launcher
python "%~dp0src\scripts\windows_launcher.py" start %*
goto finish

:try_launcher
py -3 -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if errorlevel 1 goto missing_python
py -3 "%~dp0src\scripts\windows_launcher.py" start %*
goto finish

:missing_python
echo Python 3.11 or newer is required. Install it and enable its PATH option.
if not defined REHEARSAL_NO_PAUSE pause
exit /b 1

:finish
set "result=%errorlevel%"
if not "%result%"=="0" if not defined REHEARSAL_NO_PAUSE pause
exit /b %result%
