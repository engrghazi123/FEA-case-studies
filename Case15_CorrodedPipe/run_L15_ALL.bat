@echo off
REM Case 15 (L15) - ALL corroded-pipe burst runs on the laptop: pipe without corrosion + 6 corrosion patches + 1 fine-mesh check.
REM 4 cores, about 30-40 minutes in total. Runs already finished are skipped.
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
set BP_ONLY=
set BP_CPUS=4
call "%ABQ_CMD%" python corroded_pipe_study.py
echo.
echo Finished. Results: results_burst\burst_results.csv
pause
