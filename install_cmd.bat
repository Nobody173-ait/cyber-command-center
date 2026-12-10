@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (set "PY=py -3") else (set "PY=python")

echo Installing Cyber Command Center CLI natively via pip...
%PY% -m pip install -e .
if errorlevel 1 (
  echo Installation failed. Check Python and pip.
  pause
  exit /b 1
)

echo.
echo Setup complete! 'ccc' is now installed like pip/git.
echo Open any CMD window and try:
echo   ccc list
echo   ccc catalog
echo   ccc install xss_probe
echo   ccc dns example.com
echo   ccc web
pause
