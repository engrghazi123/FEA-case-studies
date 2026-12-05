@echo off
REM Case 11 (L11) - ORNL Model 2 nozzle, SHELL model (S4R on the mid-surfaces), READ-OUT AGAIN from the finished odb files (normal and fine mesh), no new analysis, a few minutes.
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
set ORNL_STAGE=POST
set ORNL_CPUS=4
set ORNL_REFINE=1
call %ABQ% cae noGUI=ornl_model2_shell.py
set ORNL_REFINE=1.5
call %ABQ% cae noGUI=ornl_model2_shell.py
echo.
echo Finished the read-out. Results (new lines at the end): results_ornl2_shell\run_log.txt and results_ornl2_shell_fine1p5\run_log.txt
pause
