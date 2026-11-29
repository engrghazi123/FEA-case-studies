@echo off
REM Flagship 1 - Step 2: 8-MW tower benchmark, MNA + GMNA + GMNIA (long run)
REM Always runs with Abaqus 2024 HF9.
set ABQ="C:\SIMULIA\Commands\abq2024hf9.bat"
cd /d "%~dp0"
if not exist %ABQ% (
  echo Abaqus 2024 command not found: %ABQ%
  pause
  exit /b 1
)
echo Running with Abaqus 2024 HF9 ...
call %ABQ% cae noGUI=tower_benchmark_step2_nonlinear.py
echo.
echo Finished. Results are in the "results_step2" folder.
pause
