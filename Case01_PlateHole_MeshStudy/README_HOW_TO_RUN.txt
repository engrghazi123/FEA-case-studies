CASE 01 - PLATE WITH A HOLE - MESH STUDY
=========================================

What is in this folder
  plate_hole_mesh_study.py   Abaqus Python script (builds the model, runs 8 meshes, writes results)
  run_case01.bat             Starts the script (Windows)
  README_HOW_TO_RUN.txt      This file

How to run on a Windows computer with Abaqus
  1. Copy this whole folder to the computer.
  2. Double-click run_case01.bat
     (or open the Abaqus Command window, cd into this folder and type:
      abaqus cae noGUI=plate_hole_mesh_study.py)
  3. Wait until it says "Finished" (a few minutes).
  4. Copy the whole folder back to the case folder on the laptop.

What appears after the run
  results\mesh_study_results.csv   one row per mesh (Kt, error vs textbook, equilibrium check)
  results\summary.txt              short conclusion
  results\study_log.txt            log of every run
  results\*_S22.png                stress pictures (may be missing in noGUI on some versions)
  results\PlateHole_model.cae      the model
  results\*.odb, *.msg, *.dat ...  Abaqus job files

If something fails
  Bring the folder back anyway. study_log.txt and the .msg file show the error.
