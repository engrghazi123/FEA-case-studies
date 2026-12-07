@echo off
REM Case 13b (S14) chain B (12 cores): D/t 160 tube 16 D at half size, then D/t 160 tube 4 D at quarter size. About 5 h.
cd /d "%~dp0"
for %%J in (DT160_B0p5_L16_M2 DT160_B0p5_M4) do call "%~dp0run_one.bat" %%J 12
echo.
echo Finished chain B. Log: runs\run_log_S14.txt
pause
