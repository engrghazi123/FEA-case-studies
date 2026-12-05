@echo off
REM Case 09 creep pipe, part p2: P91 (n = 8.462), normal and fine mesh (Abaqus 2024, 1 core each, one after the other)
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
set CREEP_RUNS=CREEP_P91,CREEP_P91_fine
set CREEP_CPUS=1
set CREEP_PART=p2
echo Starting Case 09 part p2 (P91, two meshes) ...
call %ABQ% python creep_pipe.py
echo.
echo Finished part p2.
pause
