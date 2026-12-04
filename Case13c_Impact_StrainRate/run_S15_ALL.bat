@echo off
REM Case 13c (S15) STRAIN-RATE check of the step 2 ship impact on ONE LS-DYNA server: 3 runs in 2 chains x 12 cores.
REM The input files runs\<job>\<job>.k are already made (python monopile_impact_k.py on the laptop). About 1.5 hours.
cd /d "%~dp0"
for %%F in (find_lsdyna.bat run_one.bat run_S15_A.bat run_S15_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
for %%J in (IMP_BOW_11MJ_C40 IMP_BOW_11MJ_C3200 IMP_BOW_25MJ_C3200) do (
  if not exist "runs\%%J\%%J.k" (
    echo Missing runs\%%J\%%J.k
    pause
    exit /b 1
  )
)
start "S15 chain A" cmd /c run_S15_A.bat
timeout /t 10 /nobreak >NUL
start "S15 chain B" cmd /c run_S15_B.bat
echo.
echo 2 chains started (12 cores each). You can close this window.
echo When both windows say "Finished": bring back from runs\ only the binout*, *.k, d3hsp and run_log_S15.txt files.
pause
