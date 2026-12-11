@echo off
chcp 65001 >nul
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"

set "PYTHON_CMD="

rem Prefer the Windows Python launcher (installed with python.org).
where py >nul 2>nul
if errorlevel 1 goto try_python
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
if errorlevel 1 goto try_python
set "PYTHON_CMD=py -3"
goto run

:try_python
where python >nul 2>nul
if errorlevel 1 goto no_python
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
if errorlevel 1 goto no_python
set "PYTHON_CMD=python"
goto run

:no_python
echo.
echo Python 3.9 or newer was not found.
echo Install it from https://www.python.org/downloads/
echo During installation, enable "Add Python to PATH".
echo.
pause
exit /b 1

:run
%PYTHON_CMD% -u server.py %*
pause
