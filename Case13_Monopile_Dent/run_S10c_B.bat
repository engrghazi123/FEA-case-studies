@echo off
REM Case 13 follow-up S10c, chain B (12 cores): length study, plate B/D 0.5. D/t 160 24 D, D/t 240 12 D, D/t 80 16 D
cd /d "%~dp0"
for %%J in (DT160_B0p5_L24 DT240_B0p5_L12 DT080_B0p5_L16) do call "%~dp0run_S10_one.bat" %%J 12
echo.
echo Finished S10c chain B. Log: runs\run_log_S10.txt
pause
