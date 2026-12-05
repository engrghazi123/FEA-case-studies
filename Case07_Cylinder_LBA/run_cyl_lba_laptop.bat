@echo off
REM Case 07: linear buckling of a cylinder under axial compression vs the classical value 0.605 E t / r.
REM Linear analysis only (*BUCKLE), 12 runs, 4 cores, about 1-2 hours in total (the r/t = 400 runs are the largest).
REM Put this file and cyl_lba.py in the folder Case07_Cylinder_LBA and double-click it.
REM Finished runs are reused, so you can stop it and start it again.
cd /d "%~dp0"
set ABQ=
for %%V in (abq2024hf9 abq2025hf9 abq2024 abq2025 abq2023 abq2022) do (
  if not defined ABQ if exist "C:\SIMULIA\Commands\%%V.bat" set ABQ="C:\SIMULIA\Commands\%%V.bat"
)
if not defined ABQ (
  where abaqus >NUL 2>NUL && set ABQ=abaqus
)
if not defined ABQ (
  echo No Abaqus command found. Open the Abaqus Command window in this folder and type:
  echo    abaqus python cyl_lba.py
  pause
  exit /b 1
)
echo Using %ABQ%
set ABQ_CMD=%ABQ%
set CYL_CPUS=4
call %ABQ% python cyl_lba.py
echo.
echo Finished. Results are in results_cyl: cyl_results.csv, cyl_modes.csv, summary.txt, run_log.txt. Tell Claude.
pause
