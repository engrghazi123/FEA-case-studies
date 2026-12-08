@echo off
REM Case 20 (S22) chain B (2 cores): P3 flat bar and P4 long span (BP, BS).
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set PANEL_ONLY=SP_P3_FB200_t15_BP,SP_P3_FB200_t15_BS,SP_P4_T250_t15_L4500_BP,SP_P4_T250_t15_L4500_BS
set PANEL_CPUS=2
set PANEL_LOG=B
call %ABQ% python stiffened_panel.py
echo.
echo Finished chain B. Log: results_panel\run_log_B.txt
pause
