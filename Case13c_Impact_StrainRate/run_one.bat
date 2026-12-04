@echo off
REM Runs ONE LS-DYNA job of Case 13c (S15, strain rate):  run_S10_one.bat <job> <cores>
REM The job folder is runs\<job>\ (it holds <job>.k). All LS-DYNA files are written in that folder.
setlocal
cd /d "%~dp0"
call "%~dp0find_lsdyna.bat"
if not defined DYNA (
  echo LS-DYNA not found in C:\bin\LS-DYNA
  exit /b 1
)
if not defined MPIEXEC (
  echo mpiexec ^(MS-MPI^) not found
  exit /b 1
)
set JOB=%~1
set NP=%~2
if "%NP%"=="" set NP=12
if not exist "runs\%JOB%\%JOB%.k" (
  echo Missing runs\%JOB%\%JOB%.k
  exit /b 1
)
pushd "runs\%JOB%"
echo %date% %time%  start %JOB% on %NP% cores>> "..\run_log_S15.txt"
echo.
echo ===== %JOB% on %NP% cores, started %date% %time% =====
echo Running... (LS-DYNA messages go to runs\%JOB%\%JOB%_console.txt)
%MPIEXEC% -np %NP% %DYNA% i=%JOB%.k memory=100m memory2=20m > "%JOB%_console.txt" 2>&1
findstr /c:"N o r m a l" d3hsp >NUL 2>&1
if errorlevel 1 (
  echo %date% %time%  %JOB%: NOT normal termination - see runs\%JOB%\%JOB%_console.txt and d3hsp>> "..\run_log_S15.txt"
  echo %JOB%: NOT normal termination - see runs\%JOB%\%JOB%_console.txt
) else (
  echo %date% %time%  %JOB%: normal termination>> "..\run_log_S15.txt"
  echo %JOB%: normal termination
)
popd
endlocal
