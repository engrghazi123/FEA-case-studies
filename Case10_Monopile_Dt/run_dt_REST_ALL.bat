@echo off
REM Case 10: the 8 D/t runs left from the night (window s1 did not start them): 2 parts x 2 cores + the watcher.
cd /d "%~dp0"
for %%F in (dt_cylinder.py calibrate_dent.py run_dt_r1.bat run_dt_r2.bat auto_stop_NIGHT.bat auto_stop_NIGHT.ps1) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "Case 10 D/t - r1" cmd /c run_dt_r1.bat
timeout /t 20 /nobreak >NUL
start "Case 10 D/t - r2" cmd /c run_dt_r2.bat
timeout /t 20 /nobreak >NUL
start "Case 10 D/t - watcher" cmd /c auto_stop_NIGHT.bat
echo.
echo 2 parts and the watcher started. You can close this window.
pause
