@echo off
REM Case 13 (S10) - SHORT TEST on LS-DYNA server 2: runs only DT160_B0p5_TEST (quarter model, 0.15 s, the plate goes about 240 mm into the tube; a few minutes).
REM Checks that LS-DYNA, MS-MPI and the .k file work before the real runs.
cd /d "%~dp0"
call "%~dp0find_lsdyna.bat"
echo LS-DYNA : %DYNA%
echo mpiexec : %MPIEXEC%
call "%~dp0run_S10_one.bat" DT160_B0p5_TEST 24
echo.
echo Last 25 lines of the console output:
powershell -NoProfile -Command "Get-Content 'runs\DT160_B0p5_TEST\DT160_B0p5_TEST_console.txt' -Tail 25"
echo.
echo Error and warning lines (with the lines after them) from d3hsp and mes0000:
powershell -NoProfile -Command "Select-String -Path 'runs\DT160_B0p5_TEST\d3hsp','runs\DT160_B0p5_TEST\mes0000' -Pattern '\*\*\* Error','\*\*\* Warning' -Context 0,4 | Select-Object -First 12 | ForEach-Object { $_.ToString() }"
echo.
echo Text result files written:
dir /b runs\DT160_B0p5_TEST\glstat runs\DT160_B0p5_TEST\rcforc runs\DT160_B0p5_TEST\spcforc runs\DT160_B0p5_TEST\nodout runs\DT160_B0p5_TEST\binout* 2>NUL
echo.
echo Finished the S10 test. Copy the whole lines above (from "LS-DYNA :") to Claude.
pause
