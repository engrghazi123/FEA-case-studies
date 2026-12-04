@echo off
REM Case 12 (S9) on ONE LS-DYNA server: 2 chains x 12 cores = 24 cores. Double-click this file only.
REM   chain A: US1-US6 perfectly plastic + mesh check;  chain B: US1-US6 with hardening.  13 runs, each a few minutes.
cd /d "%~dp0"
for %%F in (find_lsdyna.bat run_S9_one.bat run_S9_A.bat run_S9_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "S9 chain A (perfectly plastic + mesh check)" cmd /c run_S9_A.bat
timeout /t 10 /nobreak >NUL
start "S9 chain B (with hardening)" cmd /c run_S9_B.bat
echo.
echo 2 chains started (12 cores each). You can close this window.
echo When both windows say "Finished", run collect_S9_results.bat.
pause
