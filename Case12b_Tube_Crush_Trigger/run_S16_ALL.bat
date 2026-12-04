@echo off
REM Case 12b (S16) TOP-TRIGGER imperfection on ONE LS-DYNA server: 6 runs, 2 chains x 12 cores, about 1 hour.
REM Question: do the folds then start at the pushed top end (as in the test photos) and does the mean force go up?
cd /d "%~dp0"
for %%F in (find_lsdyna.bat run_one.bat run_S16_A.bat run_S16_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
for %%J in (US1_HD_R2CT US2_HD_R2CT US3_HD_R2CT US4_HD_R2CT US5_HD_R2CT US6_HD_R2CT) do (
  if not exist "runs\%%J\%%J.k" (
    echo Missing runs\%%J\%%J.k
    pause
    exit /b 1
  )
)
start "S16 chain A" cmd /c run_S16_A.bat
timeout /t 10 /nobreak >NUL
start "S16 chain B" cmd /c run_S16_B.bat
echo.
echo 2 chains started (12 cores each). You can close this window.
echo When both windows say "Finished": bring back the runs folder WITHOUT the d3dump files (d3plot is needed for the fold pictures).
pause
