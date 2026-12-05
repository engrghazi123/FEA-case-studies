@echo off
REM Case 11 (L11) - ORNL Model 2 nozzle, SHELL model (S4R on the mid-surfaces), QUICK TEST on the laptop: build and mesh only (no analysis), a few minutes.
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
if not exist ornl_model2_measured.csv (
  echo Missing file: ornl_model2_measured.csv
  pause
  exit /b 1
)
set ORNL_STAGE=GEOM
set ORNL_REFINE=1
set ORNL_CPUS=4
call %ABQ% cae noGUI=ornl_model2_shell.py
echo.
echo Finished the shell mesh test. Results: results_ornl2_shell\run_log.txt and ORNL2_SH_mesh.png
pause
