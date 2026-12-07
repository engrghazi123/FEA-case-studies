@echo off
REM Case 17 deformable bow (S18) on ONE LS-DYNA server: 2 chains x 12 cores. The input files runs\<job>\<job>.k are already made
REM (on the laptop). About 3-3.5 hours in total.
cd /d "%~dp0"
for %%F in (find_lsdyna.bat run_one.bat run_S18_A.bat run_S18_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
for %%J in (BOW_SOFT_11MJ BOW_STRONG_25MJ BOW_RIGID_11MJ BOW_STRONG_11MJ BOW_SOFT_25MJ) do (
  if not exist "runs\%%J\%%J.k" (
    echo Missing runs\%%J\%%J.k
    pause
    exit /b 1
  )
)
start "S18 chain A" cmd /c run_S18_A.bat
timeout /t 10 /nobreak >NUL
start "S18 chain B" cmd /c run_S18_B.bat
echo.
echo 2 chains started (12 cores each). You can close this window.
echo When both windows say "Finished": run collect_S18_results.bat and bring back S18_results.zip.
pause
