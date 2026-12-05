@echo off
REM Case 10 D/t study - QUICK TEST on the laptop: writes 2 input files and runs only the Abaqus DATACHECK (no analysis), 1-2 min.
cd /d "%~dp0"
set ABQ=
for %%V in (abq2024hf9 abq2024 abq2025) do (
  if not defined ABQ if exist "C:\SIMULIA\Commands\%%V.bat" set ABQ="C:\SIMULIA\Commands\%%V.bat"
)
if not defined ABQ (
  echo Abaqus not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
echo Using %ABQ%

set ABQ_CMD=%ABQ%
set DT_DATACHECK=1
set DT_RUNS=DT080_GMNA,DT240_A
set DT_PART=datacheck
call %ABQ% python dt_cylinder.py
echo.
echo Finished the datacheck. Results: results_dt\run_log_datacheck.txt
pause
