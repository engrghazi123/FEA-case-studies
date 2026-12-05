@echo off
REM Case 06 - tubular T-joint SCF: all 9 joints on the LAPTOP, one after the other (4 cores, about 30-60 minutes)
REM Linear static analysis only - works on the laptop licence and on the server.
cd /d "%~dp0"
set ABQ=
for %%V in (abq2024hf9 abq2024 abq2025hf9 abq2025 abq2023) do (
  if not defined ABQ if exist "C:\SIMULIA\Commands\%%V.bat" set ABQ="C:\SIMULIA\Commands\%%V.bat"
)
if not defined ABQ (
  echo No Abaqus command found.
  pause
  exit /b 1
)
set TJ_RUNS=
set TJ_CPUS=4
echo Using %ABQ%
call %ABQ% cae noGUI=tjoint_scf.py
echo.
echo Finished. Results are in results_tjoint (run_log.txt, tjoint_summary.csv, tjoint_paths.csv). Tell Claude.
pause
