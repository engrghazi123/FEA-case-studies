@echo off
REM Case 19 (S20) on ONE server: 7 frequency runs in 2 chains x 4 cores (= 8 cores). About 15-30 minutes.
REM Check first in Task Manager (Users tab) that the server is not busy with other jobs.
cd /d "%~dp0"
for %%F in (iea15mw_soil_frequency.py beam_soil_check.py data\iea15mw_tower_geometry.csv data\iea15mw_monopile_geometry.csv run_S20_A.bat run_S20_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "S20 chain A" cmd /c run_S20_A.bat
timeout /t 20 /nobreak >NUL
start "S20 chain B" cmd /c run_S20_B.bat
echo.
echo 2 chains started (4 cores each). You can close this window.
echo When both windows say "Finished": run collect_S20_results.bat and bring back S20_results.zip.
pause
