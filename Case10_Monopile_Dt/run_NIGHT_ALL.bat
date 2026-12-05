@echo off
REM NIGHT on the server: 2 chains x 2 cores (Case 03 door runs, then the Case 10 D/t runs) + 1 watcher for both.
cd /d "%~dp0"
for %%F in (dt_cylinder.py calibrate_dent.py run_NIGHT_s1.bat run_NIGHT_s2.bat auto_stop_NIGHT.bat auto_stop_NIGHT.ps1 ..\Case03_IEA15MW_Tower\iea15mw_step7_door.py ..\Case03_IEA15MW_Tower\calibrate_dent.py ..\Case03_IEA15MW_Tower\data\iea15mw_tower_geometry.csv ..\Case03_IEA15MW_Tower\data\iea15mw_load_case.csv) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "NIGHT s1 (door no frame, then D/t)" cmd /c run_NIGHT_s1.bat
timeout /t 30 /nobreak >NUL
start "NIGHT s2 (door + frame, then D/t)" cmd /c run_NIGHT_s2.bat
timeout /t 30 /nobreak >NUL
start "NIGHT watcher" cmd /c auto_stop_NIGHT.bat
echo.
echo 2 chains and the watcher started. You can close this window.
pause
