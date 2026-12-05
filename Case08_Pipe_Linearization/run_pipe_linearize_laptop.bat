@echo off
REM Case 08: stress through the wall of a thick pipe under pressure - Abaqus vs the Lame solution, and the
REM membrane + bending + peak split (stress linearization, ASME VIII-2 Annex 5-A). Linear, 30 tiny runs, 1 core, about 10-15 minutes.
REM Put this file and pipe_linearize.py in the folder Case08_Pipe_Linearization and double-click it.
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
  echo    abaqus python pipe_linearize.py
  pause
  exit /b 1
)
echo Using %ABQ%
set ABQ_CMD=%ABQ%
set PIPE_CPUS=1
call %ABQ% python pipe_linearize.py
echo.
echo Finished. Results are in results_pipe: pipe_results.csv, pipe_paths.csv, run_log.txt. Tell Claude.
pause
