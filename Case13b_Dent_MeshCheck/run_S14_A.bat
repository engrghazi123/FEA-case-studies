@echo off
REM Case 13b (S14) chain A (12 cores): D/t 240 tube 16 D at half element size, then D/t 160 tube 4 D at half size. About 3.5 h.
cd /d "%~dp0"
for %%J in (DT240_B0p5_L16_M2 DT160_B0p5_M2) do call "%~dp0run_one.bat" %%J 12
echo.
echo Finished chain A. Log: runs\run_log_S14.txt
pause
