@echo off
REM Case 13b (S14) MESH CHECK on ONE LS-DYNA server: 4 runs in 2 chains x 12 cores = 24 cores. About 5 hours in total.
REM The input files runs\<job>\<job>.k are already made (python make_jobs_S14.py on the laptop).
cd /d "%~dp0"
for %%F in (find_lsdyna.bat run_one.bat run_S14_A.bat run_S14_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
for %%J in (DT160_B0p5_M2 DT160_B0p5_M4 DT160_B0p5_L16_M2 DT240_B0p5_L16_M2) do (
  if not exist "runs\%%J\%%J.k" (
    echo Missing runs\%%J\%%J.k
    pause
    exit /b 1
  )
)
start "S14 chain A" cmd /c run_S14_A.bat
timeout /t 10 /nobreak >NUL
start "S14 chain B" cmd /c run_S14_B.bat
echo.
echo 2 chains started (12 cores each). You can close this window.
echo When both windows say "Finished": bring back from runs\ only the binout*, *.k, d3hsp and run_log_S14.txt files.
pause
