@echo off
setlocal
cd /d "%~dp0"
set "VENV=%CD%\.venv-toolkit"
where py >nul 2>nul
if not errorlevel 1 (set "PY=py -3") else (set "PY=python")
if not exist "%VENV%\Scripts\python.exe" (
  echo Creating isolated Python environment...
  %PY% -m venv "%VENV%"
  if errorlevel 1 (echo Failed to create venv. Check Python installation and permissions.&pause&exit /b 1)
)
"%VENV%\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (echo Dependency installation failed.&pause&exit /b 1)
echo Open http://127.0.0.1:8765
"%VENV%\Scripts\python.exe" -m uvicorn app:app --host 127.0.0.1 --port 8765
pause
