@echo off
REM Case 05 - L-flange segment (contact + bolt preload), on the server: 2 parts x 2 cores + the watcher.
REM   p1 = normal mesh (tension, compression)      p2 = fine mesh (same two loads)
REM Each run: minutes to about an hour. Results: results_flange.
cd /d "%~dp0"
for %%F in (flange_segment.py run_flange_p1.bat run_flange_p2.bat auto_stop_stalled_flange.bat auto_stop_stalled_flange.ps1) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "Case 05 flange - p1 (normal mesh)" cmd /c run_flange_p1.bat
timeout /t 20 /nobreak >NUL
start "Case 05 flange - p2 (fine mesh)" cmd /c run_flange_p2.bat
timeout /t 20 /nobreak >NUL
start "Case 05 flange - watcher" cmd /c auto_stop_stalled_flange.bat
echo.
echo 2 parts and the watcher started. You can close this window.
pause
