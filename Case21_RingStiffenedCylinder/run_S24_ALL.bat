@echo off
REM Case 21 (S24) on server 1: 3 Riks runs in 2 chains x 4 cores, about 40 minutes in total. No new LBA runs.
REM Check first in Task Manager (Users tab) that the server is not busy with other jobs.
cd /d "%~dp0"
for %%F in (ring_cylinder.py run_S24_A.bat run_S24_B.bat results_ring\LBA_TEE_300.fil) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "S24 chain A" cmd /c run_S24_A.bat
timeout /t 20 /nobreak >NUL
start "S24 chain B" cmd /c run_S24_B.bat
echo.
echo 2 chains started. After 2-3 minutes look in each window: the Riks step must have started (no "error" lines).
echo When both windows say "Finished": bring back the whole results_ring folder (the .odb files are used for pictures).
pause
