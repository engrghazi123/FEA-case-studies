@echo off
REM Case 14 (L14) - QUICK TEST on the laptop: ONE coarse surface-crack run (a/c 0.5, a/t 0.5), about 1 minute.
REM Runs with "abaqus python": no Abaqus/CAE licence needed, only the solver. Results: results_crack3d\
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
set SC_ONLY=SC_ac050_at050_c
set SC_CPUS=4
call "%ABQ_CMD%" python surface_crack_study.py
echo.
echo Test finished. Tell Claude, or look at results_crack3d\run_log.txt
pause
