@echo off
REM L23b (laptop): re-run of L23 with the real test lengths (chain A) and 20 D pipes (chain B). About 1.5-2 hours. Results in results_L23b (run 1 stays in results_L23).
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
set PIPE_WORK=results_L23b
set PIPE_CHAIN=A
call %ABQ% python pipe_collapse.py
set PIPE_CHAIN=B
call %ABQ% python pipe_collapse.py
echo.
echo Finished L23b. Logs: results_L23b\run_log_A.txt and run_log_B.txt  (tell Claude)
pause
