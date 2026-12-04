@echo off
REM Case 15 (L15) - QUICK TEST on the laptop: ONE corroded-pipe burst run (d/t 0.5, L 200 mm), about 3-5 minutes.
REM Runs with "abaqus python": no Abaqus/CAE licence needed, only the solver. Results: results_burst\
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
set BP_ONLY=BP_D50_L200
set BP_CPUS=4
call "%ABQ_CMD%" python corroded_pipe_study.py
echo.
echo Test finished. Tell Claude, or look at results_burst\run_log.txt
pause
