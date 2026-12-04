@echo off
REM Case 13 follow-up S10c on LS-DYNA server 2: how long must the tube be before the dent force stops changing?
REM 6 runs (tube 12 D to 24 D long, plate B/D 0.5), 2 chains x 12 cores = 24 cores. About 1 hour in total.
REM Double-click this file only. Same model as step 1 and S10b (which ran without problems), so no test run is needed.
cd /d "%~dp0"
for %%F in (find_lsdyna.bat run_S10_one.bat run_S10c_A.bat run_S10c_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
for %%J in (DT240_B0p5_L16 DT160_B0p5_L16 DT080_B0p5_L12 DT160_B0p5_L24 DT240_B0p5_L12 DT080_B0p5_L16) do (
  if not exist "runs\%%J\%%J.k" (
    echo Missing runs\%%J\%%J.k
    pause
    exit /b 1
  )
)
start "S10c chain A" cmd /c run_S10c_A.bat
timeout /t 10 /nobreak >NUL
start "S10c chain B" cmd /c run_S10c_B.bat
echo.
echo 2 chains started (12 cores each). You can close this window.
echo When both windows say "Finished", run collect_S10_results.bat.
pause
