@echo off
title Haven - setup and start
cd /d "%~dp0"
echo.
echo  Haven: checking everything. The first time takes a few minutes.
echo.
where python >nul 2>nul
if errorlevel 1 (
  echo  Python is not installed or not found.
  echo  Install Python 3.13 from python.org and tick "Add python.exe to PATH",
  echo  then close this window and double-click START-HAVEN.bat again.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo  [1/3] Creating Haven's own Python environment...
  python -m venv .venv
  if errorlevel 1 ( echo  Could not create it. Send a screenshot of this window. & pause & exit /b 1 )
)
if not exist ".venv\haven-ready.txt" (
  echo  [2/3] Installing what Haven needs - this downloads about 100 MB, once...
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 ( echo  The install failed. Check your internet and send a screenshot. & pause & exit /b 1 )
  echo  [3/3] Running the safety and security tests...
  ".venv\Scripts\python.exe" -m unittest discover -s tests
  if errorlevel 1 ( echo  Some tests failed. Send a screenshot of this window. & pause & exit /b 1 )
  echo ready> ".venv\haven-ready.txt"
)
echo.
echo  Starting Haven...
start "" ".venv\Scripts\pythonw.exe" -m haven
if errorlevel 1 ".venv\Scripts\python.exe" -m haven
exit /b 0
