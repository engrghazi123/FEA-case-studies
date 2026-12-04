@echo off
REM Case 14 (L14) - ALL surface-crack runs on the laptop: 9 crack shapes (a/c 0.2 / 0.5 / 1.0 x a/t 0.2 / 0.5 / 0.8)
REM with the fine mesh + mesh check (coarse, normal). 4 cores, about 15 minutes in total. Runs already finished are skipped.
cd /d "%~dp0"
set ABQ_CMD=
for %%V in (abq2024hf9 abq2024 abq2025) do (
  if not defined ABQ_CMD if exist "C:\SIMULIA\Commands\%%V.bat" set ABQ_CMD=C:\SIMULIA\Commands\%%V.bat
)
if not defined ABQ_CMD (
  echo Abaqus not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
echo Using %ABQ_CMD%
set SC_ONLY=
set SC_CPUS=4
call "%ABQ_CMD%" python surface_crack_study.py
echo.
echo Finished. Results: results_crack3d\summary.csv and front_results.csv
pause
