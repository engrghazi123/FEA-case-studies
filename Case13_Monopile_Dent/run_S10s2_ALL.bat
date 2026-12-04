@echo off
REM Case 13 STEP 2 on LS-DYNA server 2: ship impact on the IEA 15 MW monopile (seabed to 15 m as shells + tower as beams).
REM 3 runs, 2 chains x 12 cores = 24 cores. About 1 hour per run (chain A has 2 runs: about 2-2.5 hours in total).
REM Double-click this file only AFTER run_S10s2_TEST.bat ran without errors.
cd /d "%~dp0"
for %%F in (find_lsdyna.bat run_S10_one.bat run_S10s2_A.bat run_S10s2_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
for %%J in (IMP_BOW_11MJ IMP_SIDE_14MJ IMP_BOW_25MJ) do (
  if not exist "runs\%%J\%%J.k" (
    echo Missing runs\%%J\%%J.k
    pause
    exit /b 1
  )
)
start "Step 2 chain A" cmd /c run_S10s2_A.bat
timeout /t 10 /nobreak >NUL
start "Step 2 chain B" cmd /c run_S10s2_B.bat
echo.
echo 2 chains started (12 cores each). You can close this window.
echo When both windows say "Finished", run collect_S10_results.bat.
pause
