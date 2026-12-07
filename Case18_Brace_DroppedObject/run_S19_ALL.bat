@echo off
REM Case 18 dropped object (S19) on ONE LS-DYNA server: 2 chains x 12 cores. The input files runs\<job>\<job>.k are already made
REM (on the laptop). About 1 hour in total.
cd /d "%~dp0"
for %%F in (find_lsdyna.bat run_one.bat run_S19_A.bat run_S19_B.bat) do (
  if not exist "%%F" (
    echo Missing file: %%F
    pause
    exit /b 1
  )
)
for %%J in (DO_DT40_BOX_0p1MJ DO_DT40_BOX_0p25MJ DO_DT40_BOX_0p5MJ DO_DT40_PIPE_0p1MJ DO_DT40_PIPE_0p25MJ DO_DT40_PIPE_0p5MJ DO_DT40_PIPE_0p25MJ_L12 DO_DT80_BOX_0p05MJ DO_DT80_BOX_0p1MJ DO_DT80_BOX_0p2MJ DO_DT80_PIPE_0p05MJ DO_DT80_PIPE_0p1MJ DO_DT80_PIPE_0p2MJ DO_DT80_PIPE_0p1MJ_L12) do (
  if not exist "runs\%%J\%%J.k" (
    echo Missing runs\%%J\%%J.k
    pause
    exit /b 1
  )
)
start "S19 chain A" cmd /c run_S19_A.bat
timeout /t 10 /nobreak >NUL
start "S19 chain B" cmd /c run_S19_B.bat
echo.
echo 2 chains started (12 cores each). You can close this window.
echo When both windows say "Finished": run collect_S19_results.bat and bring back S19_results.zip.
pause
