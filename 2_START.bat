@echo off
title Trend Intelligence V17
cd /d "%~dp0"
if not exist ".venv\installed.ok" (
  echo Trend Intelligence is not installed yet.
  echo Please run 1_INSTALL.bat first, then run 2_START.bat again.
  pause
  exit /b 1
)
echo Starting Trend Intelligence V17 ... the dashboard will open in your browser.
echo Keep this window open while you use the software. Close it to stop.
".venv\Scripts\python.exe" launch.py
if errorlevel 1 (
  echo.
  echo Could not start. Run tools\INSTALL_REPAIR.bat, then try 2_START.bat again.
  pause
  exit /b 1
)
