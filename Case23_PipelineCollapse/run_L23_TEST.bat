@echo off
REM L23 TEST (laptop): subsea pipeline collapse, Abaqus Riks vs DNV-OS-F101 eq 5.11. One pipe (test R2): LBA + Riks, about 5 minutes.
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
set PIPE_CHAIN=TEST
call %ABQ% python pipe_collapse.py
echo.
echo Finished the L23 TEST. Log: results_L23\run_log_TEST.txt  (tell Claude)
pause
