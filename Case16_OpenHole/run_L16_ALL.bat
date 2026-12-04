@echo off
REM Case 16 (L16) - open hole in a composite laminate vs Lekhnitskii - ALL 14 runs: 6 plates (steel + 5 laminates) 2D, 3 laminates with the real ply stack (shell), mesh and width checks. About 10 minutes. Runs already finished are skipped.
REM Runs with "abaqus python": no Abaqus/CAE licence needed, only the solver. Results: results_openhole\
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
set OH_ONLY=
set OH_CPUS=4
call "%ABQ_CMD%" python open_hole_study.py
echo.
echo Finished. Results: results_openhole\openhole_results.csv and results_openhole\run_log.txt
pause
