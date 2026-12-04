@echo off
REM Case 12 follow-up S9c on LS-DYNA server 1: 6 runs, 2 chains x 12 cores (about 1 hour). Double-click this file only (after the test).
REM   US1-US6 with rounded corners (2 t) AND a stronger corner zone: corner arc + 2 t of the flat sides, yield set so that
REM   the section average equals the EN 1993-1-3 cold-forming value. Question: does stronger corner steel explain the S9b gap?
cd /d "%~dp0"
for %%F in (find_lsdyna.bat run_S9_one.bat run_S9c_A.bat run_S9c_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
for %%J in (US1_HD_R2C US2_HD_R2C US3_HD_R2C US4_HD_R2C US5_HD_R2C US6_HD_R2C) do (
  if not exist "runs\%%J\%%J.k" (
    echo Missing runs\%%J\%%J.k
    pause
    exit /b 1
  )
)
start "S9c chain A" cmd /c run_S9c_A.bat
timeout /t 10 /nobreak >NUL
start "S9c chain B" cmd /c run_S9c_B.bat
echo.
echo 2 chains started (12 cores each). You can close this window.
echo When both windows say "Finished", run collect_S9_results.bat.
pause
