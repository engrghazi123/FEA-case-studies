@echo off
REM Case 06 - tubular T-joint SCF: the 9 joints under BENDING of the brace (in-plane, then out-of-plane), on the LAPTOP.
REM Linear static analysis only (works on the laptop licence). 4 cores, about 30-40 minutes in total.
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
echo In-plane bending ...
set TJ_LOAD=IPB
call %ABQ% cae noGUI=tjoint_scf.py
echo Out-of-plane bending ...
set TJ_LOAD=OPB
call %ABQ% cae noGUI=tjoint_scf.py
echo.
echo Finished. Results are in results_tjoint_IPB and results_tjoint_OPB. Tell Claude.
pause
