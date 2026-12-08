@echo off
REM Case 20 (S22) - QUICK TEST on the server: only SP_P1_T250_t15_BP (2 cores). Results: results_panel\run_log_TEST.txt
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set PANEL_ONLY=SP_P1_T250_t15_BP
set PANEL_CPUS=2
set PANEL_LOG=TEST
call %ABQ% python stiffened_panel.py
echo.
echo Test finished. Tell Claude the result in results_panel\run_log_TEST.txt
pause
