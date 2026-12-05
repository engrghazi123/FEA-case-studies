@echo off
REM Case 05 S4 GAP STUDY (tapered gap before preload), on the server: 2 parts x 2 cores + the watcher.
REM   g1 = gap at the inner flange edge (1, 2 mm)      g2 = gap at the shell side (1, 2 mm); tension, normal mesh
REM Each run: minutes to about an hour. Results: results_flange.
cd /d "%~dp0"
for %%F in (flange_segment.py run_flange_gap_g1.bat run_flange_gap_g2.bat auto_stop_stalled_gap.bat auto_stop_stalled_gap.ps1) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "Case 05 gap - g1 (inner edge)" cmd /c run_flange_gap_g1.bat
timeout /t 20 /nobreak >NUL
start "Case 05 gap - g2 (shell side)" cmd /c run_flange_gap_g2.bat
timeout /t 20 /nobreak >NUL
start "Case 05 gap - watcher" cmd /c auto_stop_stalled_gap.bat
echo.
echo 2 parts and the watcher started. You can close this window.
pause
