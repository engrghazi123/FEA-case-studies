@echo off
setlocal
cd /d "%~dp0"
title L29 automatic ANSYS runs - close this window to stop
set "EXE=C:\Program Files\ANSYS Inc\ANSYS Student\v271\ansys\bin\winx64\ANSYS271.exe"
if not exist "%EXE%" (
  echo Solver not found: "%EXE%"
  pause
  exit /b 1
)
echo This window waits for the file GO.txt in this folder.
echo GO.txt holds the names of the ANSYS jobs that Claude has prepared here.
echo It only starts ANSYS, only in this folder, and stops by itself after about 8 hours of waiting.
echo To stop it earlier, close this window.
echo.
echo L29 AUTO started %DATE% %TIME% >> run_status.txt
set /a N=0
set /a B=0

:wait
if exist STOP.txt goto finish
if exist GO.txt goto batch
set /a N+=1
if %N% GEQ 960 goto finish
ping -n 31 127.0.0.1 >nul
goto wait

:batch
set /a B+=1
if exist GO_running.txt move /y GO_running.txt GO_old_%B%.txt >nul
move /y GO.txt GO_running.txt >nul
if errorlevel 1 (
  ping -n 11 127.0.0.1 >nul
  goto wait
)
for /f "usebackq tokens=1" %%J in ("GO_running.txt") do call :one %%J
echo batch %B% finished %DATE% %TIME% >> run_status.txt
echo Batch %B% finished. Waiting for the next one ...
goto wait

:finish
echo L29 AUTO stopped %DATE% %TIME% >> run_status.txt
echo ALL DONE. You can close this window.
pause
exit /b 0

:one
if not exist "%~1.inp" (
  echo %~1 has no input file, skipped >> run_status.txt
  exit /b 0
)
if exist "%~1_RESULT.txt" (
  echo %~1 already done, skipped >> run_status.txt
  exit /b 0
)
echo %TIME% Running %~1 ...
"%EXE%" -b -np 4 -j %~1 -i %~1.inp -o %~1.out
echo %~1 exit code %ERRORLEVEL% %TIME% >> run_status.txt
if exist "%~1_RESULT.txt" (echo   finished) else (echo   no result, Claude will read the .out file)
exit /b 0
