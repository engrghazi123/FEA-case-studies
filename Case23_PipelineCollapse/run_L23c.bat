@echo off
REM L23c (laptop): 4 pipes of chain B again with smaller Riks steps (max arc 0.1), to catch the peak better. About 30-40 minutes. Results in results_L23c.
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set PIPE_CPUS=4
set PIPE_WORK=results_L23c
set PIPE_MAXARC=0.1
set PIPE_ONLY=EPP_Dt20_f050,EPP_Dt25_f050,EPP_Dt25_f150,EPP_Dt25_f200
set PIPE_CHAIN=B
call %ABQ% python pipe_collapse.py
echo.
echo Finished L23c. Log: results_L23c\run_log_B.txt  (tell Claude)
pause
