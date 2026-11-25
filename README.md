# FEA case studies – AI-assisted finite element analysis

Short, fully scripted finite element (FE) case studies in **Abaqus/Standard**, written with Python.
Every case follows the same steps:

1. **Problem** – the part, the load and the design rule or reference solution.
2. **Model** – a short description of the FE model.
3. **Check** – comparison with a hand calculation, a textbook formula or a design standard, plus a mesh study.
4. **Design study** – a script runs many design variants automatically (where relevant).
5. **Result and decision** – one chart and a clear conclusion.
6. **What AI did / what I checked** – an honest note on how AI tools (Claude) were used and what I verified myself.

## Cases

| # | Case | What is checked | Status |
|---|------|-----------------|--------|
| 01 | [Plate with a central hole](Case01_PlateHole_MeshStudy/) | Stress concentration factor vs. Peterson / Heywood, automatic mesh study, equilibrium check | Script ready, results pending |

More cases will follow (lifting lug to Eurocode 3, creep of a heated part, thin cylinder buckling).

## How the cases are run

Each case is one self-contained folder: the Abaqus Python script, a start file (`run_caseXX.bat`) and a README.
Run it from the Abaqus Command window inside the folder:

```
abaqus cae noGUI=<script>.py
```

Results (CSV tables, summary, pictures) are written to a `results/` sub-folder. Large Abaqus files (`.odb`, `.cae`, …) are not stored in this repository.

## Notes

- Abaqus was used under an academic licence for educational, non-commercial work.
- All figures and results in this repository are my own. Textbook and paper sources are cited in each case.

Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation.
