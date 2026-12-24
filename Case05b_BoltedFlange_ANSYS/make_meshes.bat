@echo off
cd /d "%~dp0"
python make_flange_mesh.py FL_T_test 0.6
python make_flange_mesh.py FL_A_tension 1
python make_flange_mesh.py FL_B_compression 1
python make_flange_mesh.py FL_C_tension_fine 1.4
python make_flange_mesh.py FL_D_tension_gap2 1 2
python make_run_files.py
pause
