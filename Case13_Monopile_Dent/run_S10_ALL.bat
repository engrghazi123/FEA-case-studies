@echo off
REM Case 13 (S10 step 1) on LS-DYNA server 2: 2 chains x 12 cores = 24 cores. Double-click this file only.
REM   10 runs (quarter models): tubes D = 10 m, D/t 80 / 160 / 240, dented by a rigid flat plate of width B/D = 0.25 / 0.5 / 1, + 1 check run with ELFORM 16.
cd /d "%~dp0"
for %%F in (find_lsdyna.bat run_S10_one.bat run_S10_A.bat run_S10_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
start "S10 chain A" cmd /c run_S10_A.bat
timeout /t 10 /nobreak >NUL
start "S10 chain B" cmd /c run_S10_B.bat
echo.
echo 2 chains started (12 cores each). You can close this window.
echo When both windows say "Finished", run collect_S10_results.bat.
pause
