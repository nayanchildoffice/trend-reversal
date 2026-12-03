@echo off
title Trend Intelligence V17 - Install
cd /d "%~dp0"
echo ============================================================
echo   Trend Intelligence V17 - STEP 1: INSTALL + DESKTOP SETUP
echo ============================================================
echo  - Installs Python 3.12 if missing (via winget)
echo  - Installs all required packages (2-5 minutes, internet needed)
echo  - Creates the "Trend Intelligence" icon on your Desktop
echo  - Schedules the daily 08:30 research refresh
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup\install.ps1"
if errorlevel 1 (
  echo.
  echo INSTALL FAILED - read the message above. Details: logs\install.log
  echo Check internet / proxy with tools\TEST_CONNECTION.bat, then run 1_INSTALL.bat again.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo   INSTALL COMPLETE
echo   Next time: double-click 2_START.bat or the Desktop icon
echo   "Trend Intelligence".
echo ============================================================
pause
