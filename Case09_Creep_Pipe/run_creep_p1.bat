@echo off
REM Case 09 creep pipe, part p1: what-if runs n = 1, 3, 5 (Abaqus 2024, 1 core each, one after the other)
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set CREEP_RUNS=CREEP_n1,CREEP_n3,CREEP_n5
set CREEP_CPUS=1
set CREEP_PART=p1
echo Starting Case 09 part p1 (n = 1, 3, 5) ...
call %ABQ% python creep_pipe.py
echo.
echo Finished part p1.
pause
