@echo off
REM Case 10 follow-up - QUICK TEST on the laptop: writes 2 input files (long tube, finer mesh) and runs only the Abaqus DATACHECK, 1-2 min.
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
set DT_PART=datacheck
set DT_L=4
set DT_MESH=1
set DT_RUNS=DT240_A
call %ABQ% python dt_cylinder.py
set DT_L=2
set DT_MESH=1.5
set DT_RUNS=DT240_GMNA
call %ABQ% python dt_cylinder.py
echo.
echo Finished the datacheck. Results: results_dt_long\run_log_datacheck.txt and results_dt_mesh\run_log_datacheck.txt
pause
