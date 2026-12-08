@echo off
REM Case 20 (S22) chain A (2 cores): P1 and P2 (BP, BS) + the P1 mesh check.
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set PANEL_ONLY=SP_P1_T250_t15_BP,SP_P1_T250_t15_BS,SP_P2_T250_t11_BP,SP_P2_T250_t11_BS,SP_P1_T250_t15_BP_MESH2
set PANEL_CPUS=2
set PANEL_LOG=A
call %ABQ% python stiffened_panel.py
echo.
echo Finished chain A. Log: results_panel\run_log_A.txt
pause
