@echo off
REM Case 10 - re-run of L9 (linear buckling) with the REBUILT script, into a new folder, to prove it gives the same numbers as results_dt_LBA. 4 cores, about 10 min.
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
set DT_LBA=1
set DT_RUNS=
set DT_CPUS=4
set DT_PART=lba
set DT_WORK=results_dt_LBA_recheck
call %ABQ% python dt_cylinder.py
echo.
echo Finished. Compare results_dt_LBA_recheck\dt_lba.csv with results_dt_LBA\dt_lba.csv
pause
