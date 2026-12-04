@echo off
REM Case 12 follow-up S9c - SHORT TEST on LS-DYNA server 1: US1_HD_R2C_TEST (rounded corners + stronger corner zone + soft contact, 3 ms, about 1 minute)
cd /d "%~dp0"
call "%~dp0find_lsdyna.bat"
echo LS-DYNA : %DYNA%
call "%~dp0run_S9_one.bat" US1_HD_R2C_TEST 12
echo.
powershell -NoProfile -Command "Get-Content 'runs\US1_HD_R2C_TEST\US1_HD_R2C_TEST_console.txt' -Tail 8"
echo.
echo Error and warning lines from d3hsp and mes0000:
powershell -NoProfile -Command "Select-String -Path 'runs\US1_HD_R2C_TEST\d3hsp','runs\US1_HD_R2C_TEST\mes0000' -Pattern '\*\*\* Error','\*\*\* Warning' -Context 0,4 | Select-Object -First 12 | ForEach-Object { $_.ToString() }"
echo.
echo Finished the S9c test. Copy the lines above to Claude.
pause
