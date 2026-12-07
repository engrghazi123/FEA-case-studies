@echo off
REM Case 12c (S17) chain A (12 cores): steel curve continued after the tensile strength, US4, US1, US5. About 1 h.
cd /d "%~dp0"
for %%J in (US4_HX_R2CT US1_HX_R2CT US5_HX_R2CT) do call "%~dp0run_one.bat" %%J 12
echo.
echo Finished chain A. Log: runs\run_log_S17.txt
pause
