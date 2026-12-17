@echo off
REM L23 MAIN (laptop): subsea pipeline collapse, Abaqus Riks vs DNV-OS-F101 eq 5.11. Chain A = 11 tests of Xu et al. 2022 + 1 run without end-cap force; chain B = 11 DNV sweep pipes. About 60-90 minutes.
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
set PIPE_CHAIN=A
call %ABQ% python pipe_collapse.py
set PIPE_CHAIN=B
call %ABQ% python pipe_collapse.py
echo.
echo Finished L23. Logs: results_L23\run_log_A.txt and run_log_B.txt  (tell Claude)
pause
