@echo off
REM Case 13 (S10) chain A (12 cores): D/t 240 with B/D 0.5 and 1, D/t 160 with B/D 0.5, then D/t 80 (3 widths)
cd /d "%~dp0"
for %%J in (DT240_B0p5 DT160_B0p5 DT240_B1 DT080_B0p5 DT080_B0p25 DT080_B1) do call "%~dp0run_S10_one.bat" %%J 12
echo.
echo Finished S10 chain A. Log: runs\run_log_S10.txt
pause
