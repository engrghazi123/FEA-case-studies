# FEA case studies – AI-assisted finite element analysis

Short, fully scripted finite element (FE) case studies in **Abaqus/Standard**, written with Python.
Every case follows the same steps:

1. **Problem** – the part, the load and the design rule or reference solution.
2. **Model** – a short description of the FE model.
3. **Check** – comparison with a hand calculation, a textbook formula, a design standard or a published benchmark, plus a mesh study.
4. **Design study** – a script runs many design variants automatically (where relevant).
5. **Result and decision** – charts and a clear conclusion.
6. **What AI did / what I checked** – an honest note on how AI tools (Claude) were used and what I verified myself.

## Cases

| # | Case | What is checked | Result |
|---|------|-----------------|--------|
| 01 | [Plate with a central hole](Case01_PlateHole_MeshStudy/) | Stress concentration factor vs. Peterson / Heywood, mesh study, equilibrium check | Converged K<sub>t</sub> = 2.52, within 0.6 % of the textbook values |
| 02 | [Buckling of an 8 MW wind turbine tower](Case02_TowerBuckling/) | All 11 analyses of a published benchmark (LBA, MNA, GMNA, GMNIA with dents to EN 1993-1-6) | Every load factor within 0.35 % of the published values |
| 04 | [Crack in a 3-point bend specimen](Case04_Crack_SENB/) | J-integral K<sub>I</sub> vs. the ASTM E399 formula and Bakker (1995) | Within 0.07 % of Bakker; explains a 2.7 % gap to the ASTM formula |

More cases will follow (IEA 15 MW tower with dents, door opening in a tower shell, creep of a heated part).

## How the cases are run

Each case is one self-contained folder with the Python scripts, start files (`.bat`) and a README that explains how to run it.
Most scripts run without the Abaqus GUI, for example:

```
abaqus cae noGUI=<script>.py
abaqus python <script>.py
```

Results (CSV tables, summaries, charts and pictures) are stored in each case folder. Large Abaqus files (`.odb`, `.cae`, …) are not stored in this repository.

## Notes

- Abaqus was used under an academic licence for educational, non-commercial work.
- All figures and results in this repository are my own. Textbook and paper sources are cited in each case; copyrighted papers are not stored here.

Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation. [LinkedIn](https://www.linkedin.com/in/amer-riaz-ghazi-311440108)
