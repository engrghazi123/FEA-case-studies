@echo off
REM Case 13 follow-up S10c, chain A (12 cores): length study, plate B/D 0.5. D/t 240 16 D, D/t 160 16 D, D/t 80 12 D
cd /d "%~dp0"
for %%J in (DT240_B0p5_L16 DT160_B0p5_L16 DT080_B0p5_L12) do call "%~dp0run_S10_one.bat" %%J 12
echo.
echo Finished S10c chain A. Log: runs\run_log_S10.txt
pause
