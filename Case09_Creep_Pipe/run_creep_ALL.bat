@echo off
REM Case 09 - creep of a thick P91 pipe under pressure, on the server: 2 parts x 1 core + the watcher.
REM   p1 = what-if runs n = 1, 3, 5      p2 = P91 (n = 8.462), normal and fine mesh
REM Each run is small (minutes). Results: results_creep.
cd /d "%~dp0"
for %%F in (creep_pipe.py run_creep_p1.bat run_creep_p2.bat auto_stop_stalled_creep.bat auto_stop_stalled_creep.ps1) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "Case 09 creep - p1 (n = 1, 3, 5)" cmd /c run_creep_p1.bat
timeout /t 20 /nobreak >NUL
start "Case 09 creep - p2 (P91)" cmd /c run_creep_p2.bat
timeout /t 20 /nobreak >NUL
start "Case 09 creep - watcher" cmd /c auto_stop_stalled_creep.bat
echo.
echo 2 parts and the watcher started. You can close this window.
pause
