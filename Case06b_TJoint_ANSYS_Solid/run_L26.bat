@echo off
setlocal
cd /d "%~dp0"
set "EXE=C:\Program Files\ANSYS Inc\ANSYS Student\v271\ansys\bin\winx64\ANSYS271.exe"
if not exist "%EXE%" (
  echo Solver not found: "%EXE%"
  echo Solver not found > run_status.txt
  pause
  exit /b 1
)
echo L26 started %DATE% %TIME% >> run_status.txt
for %%J in (TJ_C_intact_flat TJ_A_open_fillet TJ_B_intact_fillet TJ_D_intact_flat_fine) do call :one %%J
echo.
echo ALL RUNS TRIED. You can close this window.
pause
exit /b 0

:one
if exist %1_RESULT.txt (
  echo %1 already done, skipped.
  exit /b 0
)
echo Running %1 ...
"%EXE%" -b -np 4 -j %1 -i %1.inp -o %1.out
echo %1 exit code %ERRORLEVEL% %TIME% >> run_status.txt
if not exist %1_RESULT.txt (
  echo   No result, trying again in shared-memory mode...
  "%EXE%" -b -smp -np 2 -j %1_smp -i %1.inp -o %1_smp.out
  echo %1 smp exit code %ERRORLEVEL% %TIME% >> run_status.txt
)
if exist %1_RESULT.txt (type %1_RESULT.txt) else (echo   %1 FAILED, Claude will read the .out file.)
echo.
exit /b 0
