@echo off
REM Case 22 (S21) - thermal shock in a thick pipe on the server: 2 coupled temperature-displacement runs
REM (60 and 120 elements through the wall), 1 core each, seconds to a few minutes. Runs already finished are skipped.
cd /d "%~dp0"
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
if not exist %ABQ% set ABQ="C:\SIMULIA\Commands\abq2024.bat"
if not exist %ABQ% (
  echo Abaqus 2024 not found in C:\SIMULIA\Commands
  pause
  exit /b 1
)
set ABQ_CMD=%ABQ%
for %%F in (thermal_shock_pipe.py) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
set SHOCK_CPUS=1
call %ABQ% python thermal_shock_pipe.py
echo.
echo Finished. Now run collect_S21_results.bat and bring back S21_results.zip.
pause
