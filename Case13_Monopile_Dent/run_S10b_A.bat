@echo off
REM Case 13 follow-up S10b, chain A (12 cores): 8 D long tubes, D/t 240 and 80, plate B/D 0.5
cd /d "%~dp0"
for %%J in (DT240_B0p5_L8 DT080_B0p5_L8) do call "%~dp0run_S10_one.bat" %%J 12
echo.
echo Finished S10b chain A. Log: runs\run_log_S10.txt
pause