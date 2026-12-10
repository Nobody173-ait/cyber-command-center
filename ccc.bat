@echo off
setlocal
set "ROOT=%~dp0"
set "VENV_PY=%ROOT%.venv-toolkit\Scripts\python.exe"
if exist "%VENV_PY%" (
  "%VENV_PY%" "%ROOT%ccc.py" %*
  exit /b %errorlevel%
)
where py >nul 2>nul
if not errorlevel 1 (
  py -3 "%ROOT%ccc.py" %*
  exit /b %errorlevel%
)
python "%ROOT%ccc.py" %*
exit /b %errorlevel%
