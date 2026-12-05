@echo off
REM 8-MW tower: coarse-mesh study (GMNA + GMNIA A, C, B, one after the other, 2 cores) + the watcher.
REM Uses results_2024\LBA_m050_LC1.odb if it is there, otherwise the script makes the dent shape itself. Results: results_mesh050
cd /d "%~dp0"
for %%F in (tower_benchmark_mesh050_nonlinear.py run_mesh050_nonlinear.bat auto_stop_stalled_mesh050.bat auto_stop_stalled_mesh050.ps1) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "8 MW coarse mesh - runs" cmd /c run_mesh050_nonlinear.bat
timeout /t 30 /nobreak >NUL
start "8 MW coarse mesh - watcher" cmd /c auto_stop_stalled_mesh050.bat
echo.
echo Runs and watcher started. You can close this window.
pause
