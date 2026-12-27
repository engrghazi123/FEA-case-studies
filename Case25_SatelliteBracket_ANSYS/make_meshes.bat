@echo off
cd /d "%~dp0"
python make_bracket_mesh.py SB_T_test tb=2.5 ts=2.5 tr=2.5 wb=8 ws=8 wr=15 size=8
python make_bracket_mesh.py SB_A_start tb=6 ts=6 tr=4 size=5
python make_bracket_mesh.py SB_B_light tb=2.5 ts=2.5 tr=2.5 wb=8 ws=8 wr=15 size=5
python make_bracket_mesh.py SB_C_light_fine tb=2.5 ts=2.5 tr=2.5 wb=8 ws=8 wr=15 size=3.4
python make_run_files.py
pause
