@echo off
REM Case 21 (S23) on ONE server: 4 LBA + 5 Riks runs (79 000 - 95 000 shells), about 1-3 hours in total, in 2 chains x 4 cores.
REM Check first in Task Manager (Users tab) that the server is not busy with other jobs.
cd /d "%~dp0"
for %%F in (ring_cylinder.py run_S23_A.bat run_S23_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "S23 chain A" cmd /c run_S23_A.bat
timeout /t 20 /nobreak >NUL
start "S23 chain B" cmd /c run_S23_B.bat
echo.
echo 2 chains started. You can close this window.
echo When both windows say "Finished": run collect_S23_results.bat and bring back S23_results.zip.
pause
