@echo off
REM Case 16 (L16) - open hole in a composite laminate vs Lekhnitskii - SHORT TEST: one run only (quasi-isotropic laminate, 2D model), about 1 minute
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
set OH_ONLY=OH_QI_2D_n
set OH_CPUS=4
call "%ABQ_CMD%" python open_hole_study.py
echo.
echo Finished. Results: results_openhole\openhole_results.csv and results_openhole\run_log.txt
pause
