@echo off
REM Case 20 (S22) on ONE server: 9 small Riks runs (4 700 - 18 700 shells), about 15-40 minutes in total, in 2 chains x 2 cores.
REM Check first in Task Manager (Users tab) that the server is not busy with other jobs.
cd /d "%~dp0"
for %%F in (stiffened_panel.py run_S22_A.bat run_S22_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "S22 chain A" cmd /c run_S22_A.bat
timeout /t 20 /nobreak >NUL
start "S22 chain B" cmd /c run_S22_B.bat
echo.
echo 2 chains started. You can close this window.
echo When both windows say "Finished": run collect_S22_results.bat and bring back S22_results.zip.
pause
