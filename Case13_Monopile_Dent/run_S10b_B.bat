@echo off
REM Case 13 follow-up S10b, chain B (12 cores): D/t 160, plate B/D 0.5, tube 12 D and 8 D long
cd /d "%~dp0"
for %%J in (DT160_B0p5_L12 DT160_B0p5_L8) do call "%~dp0run_S10_one.bat" %%J 12
echo.
echo Finished S10b chain B. Log: runs\run_log_S10.txt
pause