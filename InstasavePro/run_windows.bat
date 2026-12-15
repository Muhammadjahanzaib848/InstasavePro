@echo off
setlocal
cd /d "%~dp0"
echo ================================================
echo          INSTASAVEPRO
echo ================================================
if not exist .venv (
  echo Creating Python virtual environment...
  py -3 -m venv .venv
  if errorlevel 1 python -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo.
  echo Dependency installation failed. Check your internet connection and Python installation.
  pause
  exit /b 1
)
echo.
echo Opening http://127.0.0.1:8000
echo Press CTRL+C to stop the server.
python -m uvicorn app:app --host 127.0.0.1 --port 8000
pause
