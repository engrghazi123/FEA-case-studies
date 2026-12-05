@echo off
REM Case 10 S8 on the server (night 2-3 Dec): 2 chains x 2 cores (= 4 cores) + 1 watcher. Double-click this file only.
REM   both chains: the 15 tubes (D/t 80-240, perfect / class A / class C) under AXIAL COMPRESSION -> results_dt_axial
REM   then, at the end of each chain: bending re-runs of the 3 long perfect tubes that stalled (D/t 120, 160, 240),
REM   smaller arc length -> results_dt_long (jobs ending in _R)
cd /d "%~dp0"
for %%F in (dt_cylinder.py calibrate_dent.py run_S8_s5.bat run_S8_s6.bat auto_stop_S8.bat auto_stop_S8.ps1 check_progress_S8.bat check_progress_S8.ps1) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "S8 s5 (axial D/t 80, 240, 160 A/perfect; re-run 120)" cmd /c run_S8_s5.bat
timeout /t 30 /nobreak >NUL
start "S8 s6 (axial D/t 120, 200, 160 C; re-runs 160, 240)" cmd /c run_S8_s6.bat
timeout /t 30 /nobreak >NUL
start "S8 watcher" cmd /c auto_stop_S8.bat
echo.
echo 2 chains (4 cores) and the watcher started. You can close this window.
echo Check the progress any time with check_progress_S8.bat (do not click inside the run windows).
pause
