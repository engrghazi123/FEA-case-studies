@echo off
REM Case 11 (L11) on the server: normal mesh and the mesh check side by side (2 windows x 2 cores) + a time-limit watcher.
cd /d "%~dp0"
for %%F in (ornl_model2.py ornl_model2_measured.csv run_ornl2_s1.bat run_ornl2_s2.bat auto_stop_ornl2.bat auto_stop_ornl2.ps1) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "Case 11 - s1 normal mesh" cmd /c run_ornl2_s1.bat
timeout /t 20 /nobreak >NUL
start "Case 11 - s2 fine mesh" cmd /c run_ornl2_s2.bat
timeout /t 20 /nobreak >NUL
start "Case 11 - watcher" cmd /c auto_stop_ornl2.bat
echo.
echo 2 runs and the watcher started. You can close this window.
pause
