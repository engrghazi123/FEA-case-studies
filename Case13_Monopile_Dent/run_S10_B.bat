@echo off
REM Case 13 (S10) chain B (12 cores): D/t 160 with B/D 0.25 and 1, D/t 240 with B/D 0.25, then the ELFORM 16 check run
cd /d "%~dp0"
for %%J in (DT160_B0p25 DT160_B1 DT240_B0p25 DT160_B0p5_EF16) do call "%~dp0run_S10_one.bat" %%J 12
echo.
echo Finished S10 chain B. Log: runs\run_log_S10.txt
pause
