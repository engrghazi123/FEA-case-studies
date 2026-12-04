@echo off
REM Case 12 (S9) - SHORT TEST on the LS-DYNA server: runs only US1_PP_TEST (3 ms of the crush, about 1 minute).
REM Checks that LS-DYNA, MS-MPI and the .k file work before the real runs.
cd /d "%~dp0"
call "%~dp0find_lsdyna.bat"
echo LS-DYNA : %DYNA%
echo mpiexec : %MPIEXEC%
call "%~dp0run_S9_one.bat" US1_PP_TEST 12
echo.
echo Last 25 lines of the console output:
powershell -NoProfile -Command "Get-Content 'runs\US1_PP_TEST\US1_PP_TEST_console.txt' -Tail 25"
echo.
echo Error and warning lines (with the lines after them) from d3hsp and mes0000:
powershell -NoProfile -Command "Select-String -Path 'runs\US1_PP_TEST\d3hsp','runs\US1_PP_TEST\mes0000' -Pattern '\*\*\* Error','\*\*\* Warning' -Context 0,4 | Select-Object -First 12 | ForEach-Object { $_.ToString() }"
echo.
echo Text result files written:
dir /b runs\US1_PP_TEST\glstat runs\US1_PP_TEST\spcforc runs\US1_PP_TEST\bndout runs\US1_PP_TEST\nodout runs\US1_PP_TEST\binout* 2>NUL
echo.
echo Finished the S9 test. Copy the whole lines above (from "LS-DYNA :") to Claude.
pause
