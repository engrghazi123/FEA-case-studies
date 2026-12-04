@echo off
REM Case 13 STEP 2 - SHORT TEST on LS-DYNA server 2: IMP_BOW_TEST (ship impact on the IEA 15 MW monopile, first 0.02 s, about 2-4 minutes)
cd /d "%~dp0"
call "%~dp0find_lsdyna.bat"
echo LS-DYNA : %DYNA%
call "%~dp0run_S10_one.bat" IMP_BOW_TEST 24
echo.
powershell -NoProfile -Command "Get-Content 'runs\IMP_BOW_TEST\IMP_BOW_TEST_console.txt' -Tail 8"
echo.
echo Error and warning lines from d3hsp and mes0000:
powershell -NoProfile -Command "Select-String -Path 'runs\IMP_BOW_TEST\d3hsp','runs\IMP_BOW_TEST\mes0000' -Pattern '\*\*\* Error','\*\*\* Warning' -Context 0,4 | Select-Object -First 12 | ForEach-Object { $_.ToString() }"
echo.
echo Finished the step 2 test. Copy the lines above to Claude.
pause
