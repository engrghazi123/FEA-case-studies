@echo off
REM Case 12 (S9) chain A (12 cores): the 6 tubes with PERFECTLY PLASTIC steel (paper's model), then the mesh check US1 (2.5 mm)
cd /d "%~dp0"
for %%J in (US1_PP US2_PP US3_PP US4_PP US5_PP US6_PP US1_PP_M2p5) do call "%~dp0run_S9_one.bat" %%J 12
echo.
echo Finished S9 chain A. Log: runs\run_log_S9.txt
pause
