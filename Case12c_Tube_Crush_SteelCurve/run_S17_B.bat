@echo off
REM Case 12c (S17) chain B (12 cores): steel curve continued after the tensile strength, US3, US2, US6. About 1 h.
cd /d "%~dp0"
for %%J in (US3_HX_R2CT US2_HX_R2CT US6_HX_R2CT) do call "%~dp0run_one.bat" %%J 12
echo.
echo Finished chain B. Log: runs\run_log_S17.txt
pause
