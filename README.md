# FEA case studies – AI-assisted finite element analysis

Short, fully scripted finite element (FE) case studies in **Abaqus/Standard** (implicit), **ANSYS** (implicit) and **LS-DYNA** (explicit),
written with Python. Every case follows the same steps:

1. **Problem** – the part, the load and the design rule or reference solution.
2. **Model** – a short description of the FE model.
3. **Check** – comparison with a hand calculation, a textbook formula, a design standard, a published benchmark or published tests, plus a mesh study.
4. **Design study** – a script runs many design variants automatically (where relevant).
5. **Result and decision** – charts and a clear conclusion, including what did **not** match.
6. **What AI did / what I checked** – an honest note on how AI tools (Claude) were used and what I verified myself.

## Cases

### Abaqus/Standard

| # | Case | What is checked | Result |
|---|------|-----------------|--------|
| 01 | [Plate with a hole: stress concentration and mesh convergence, checked against Peterson](Case01_PlateHole_MeshStudy/) | Stress concentration factor vs. Peterson / Heywood, mesh study, equilibrium check | Converged K<sub>t</sub> = 2.52, within 0.6 % of the textbook values |
| 02 | [8 MW wind turbine tower: shell buckling benchmark to EN 1993-1-6 (LBA to GMNIA)](Case02_TowerBuckling/) | All 11 analyses of a published benchmark (LBA, MNA, GMNA, GMNIA with dents to EN 1993-1-6) | Every load factor within 0.35 % of the published values |
| 03 | [IEA 15 MW wind turbine tower: shell buckling (EN 1993-1-6), door opening and weld fatigue (DNV-RP-C203)](Case03_IEA15MW_Tower/) | GMNIA to EN 1993-1-6 with code dents, load spread, dents at the welds, door opening; natural frequency vs. the NREL report | Passes by 0.07 % without a dent; class A dent −10 %, class C −28 %; spreading the wind load +23 %; bare door −3.2 %; f<sub>1</sub> 0.179 Hz (NREL 0.170 Hz) |
| 04 | [Cracked bend specimen: stress intensity factor (J-integral), BS 7910 assessment and fatigue crack growth](Case04_Crack_SENB/) | J-integral K<sub>I</sub> vs. the ASTM E399 formula and Bakker (1995); Part 2: BS 7910 failure assessment diagram and fatigue crack growth | Within 0.07 % of Bakker; explains a 2.7 % gap to the ASTM formula; Part 2: 5 mm crack grows to the critical ~30 mm in about 2.65 million cycles (4.5 % shorter with the handbook K) |
| 05 | [Bolted L-flange of a wind turbine tower: bolt load transfer and bolt fatigue (EN 1993-1-9)](Case05_Bolted_Flange/) | Share of the wall force that reaches the preloaded bolt vs. the Schmidt–Neuper hand method; tapered gap; bolt fatigue | Before the flange opens the bolt sees about 2.8 % of the wall force (hand method 17 %); at the highest load the FE bolt force is 19 % lower |
| 06 | [Offshore tubular T-joint: hot-spot stress concentration factors vs. Efthymiou (DNV-RP-C203)](Case06_TubularJoint_SCF/) | Hot-spot stress concentration factors of 9 joints × 3 loads vs. the Efthymiou equations (DNV-RP-C203); shell and solid with weld | Chord side FE / equation 1.07 (axial), 1.00 (in-plane), 0.80 (out-of-plane); a solid model with the weld is needed for the brace side. **Corrected in 06b:** the chord wall was cut open under the brace |
| 07 | [Cylinder under axial compression: linear buckling verified against classical theory](Case07_Cylinder_LBA/) | Linear buckling of 8 cylinders (r/t 50–400) vs. the classical formula; mesh study | Within 2.5 % of the classical stress (mesh study 1.002 ×); 11 buckle shapes within 1.9 % of the same load |
| 08 | [Pressure vessel wall: stress linearization (ASME VIII-2 / EN 13445-3) and elements through the thickness](Case08_Pipe_Linearization/) | Membrane + bending stress (ASME VIII-2 / EN 13445-3 method) vs. the exact Lamé solution, elements through the wall | 8-node elements: 2–4 through the wall within 0.2 %; 4-node elements: 1 element up to 26 % too low (unsafe), 8–16 needed |
| 09 | [P91 steam pipe at 650 °C: creep stress redistribution verified against the textbook solution](Case09_Creep_Pipe/) | Creep stress redistribution through the wall vs. the textbook steady-state solution | The peak stress moves from the inside to the outside wall; steady state within 0.04 % of the textbook |
| 10 | [Monopile tubes, D/t 80–240: bending and axial buckling strength with weld dents (EN 1993-1-6)](Case10_Monopile_Dt/) | Bending and axial strength for D/t 80–240, with and without EN 1993-1-6 class C weld dents, vs. the 2007 code | Peak moment 0.96 → 0.82 M<sub>pl</sub>; a class C dent costs 8 % (D/t 80) to 27 % (D/t 240) in bending, 8–23 % axially |
| 11 | [Pressure vessel nozzle: shell FE model validated against 456 strain gauges (ORNL test)](Case11_ORNL_Nozzle/) | Shell model of the ORNL-5021 Model 2 nozzle vs. the measured strains under internal pressure | Gauge lines agree reasonably (mean difference 0.23–0.48 × nominal); at the junction the model is 27 % low (6.6 × vs. 9.0 × nominal), as was ORNL's own 1975 model |
| 14 | [Surface crack in a plate: 3D stress intensity factors vs. Newman–Raju and NASA results](Case14_SurfaceCrack/) | K along the crack front (3D contour integrals) vs. the Newman–Raju (1981) equation and the original NASA 3D FE results (TP-1578), tension and bending, 9 crack shapes, 3 meshes | Tension within ±5 % for 6 of 9 cracks; vs. the NASA FE results within 0.3–3.5 % for 3 of 4 shapes; the long, deep crack (a/c 0.2, a/t 0.8) is 7–13 % higher than NASA under both loads |
| 15 | [Corroded pipeline: burst pressure by elastic-plastic FE vs. DNV-RP-F101](Case15_CorrodedPipe/) | Elastic-plastic burst (Riks) of an X65 pipe with a corrosion patch vs. DNV-RP-F101; hand check; mesh check | FE 12–16 % above DNV for most patches (25 % for the deepest): DNV is on the safe side; plain pipe within 0.7 % of theory |
| 16 | [Carbon/epoxy laminate with a hole: stress concentration vs. Lekhnitskii](Case16_OpenHole/) | Hoop stress along the hole edge vs. the Lekhnitskii solution for 5 carbon/epoxy ply stacks (laminate theory), real ply stack check, mesh and width check | K<sub>t</sub> from 2.4 to 6.8 depending on the ply stack; Abaqus within 0.5 % of Lekhnitskii for every laminate, including the 55° peak of the ±45° laminate |
| 19 | [IEA 15 MW tower and monopile: soil–structure interaction and natural frequency (p-y springs)](Case19_IEA15MW_SoilSprings/) | First natural frequency with a clamped base, the NREL report seabed springs, DNV p-y springs on the embedded pile (3 friction angles) and water mass; beam check | p-y soil lowers f1 by 10–12 % (0.179 → 0.158–0.162 Hz); the NREL value 0.170 Hz lies between; water changes f1 by less than 1 %; shell and beam within 1.7 % |
| 20 | [Stiffened steel deck panel: ultimate strength in compression vs. DNV-CG-0128](Case20_StiffenedPanel/) | Ultimate strength of 4 deck panels (Riks, imperfections in two bow directions) vs. the DNV-CG-0128 load–end shortening curves; mesh check | Weaker FE run 4–8 % below DNV in all panels; bow towards the stiffeners always governs; finer mesh −0.2 % |
| 21 | [Ring-stiffened cylinder under external pressure: collapse strength vs. DNVGL-RP-C202](Case21_RingStiffenedCylinder/) | Collapse (Riks, 20 mm dimple and oval imperfections) of a 4 m radius cylinder with 4 ring designs vs. DNVGL-RP-C202 (shell buckling between rings, panel ring buckling); end condition, dimple size and position | T rings: Abaqus 4 % below to 13 % above DNV; light flat-bar ring 2.2 × the DNV ring check; a dimple next to the bulkhead is 21 % worse than in a middle bay |
| 22 | [Thick-walled pipe under thermal shock: transient thermal stress verified against the exact solution](Case22_ThermalShock_Pipe/) | Transient temperature and thermal stress (coupled temperature–displacement) vs. the exact Bessel-series solution; mesh and time-step check | Within 0.7 % of the exact stress at all times with small time steps; larger steps gave up to +5 % late in the cooling |
| 23 | [Subsea pipe under outside water pressure: collapse vs. 11 published tests and DNV-OS-F101](Case23_PipelineCollapse/) | Collapse (Riks, uniform ovality) of 11 tested steel pipes (Xu et al. 2022, D/t 24–82) and an X65-type pipe (D/t 15–45, ovality 0.25–2 %) vs. the DNV-OS-F101 system-collapse equation; model length and end-cap force | Abaqus 0.84–1.02 × test (mean 0.96); 3–4 % above DNV for D/t 25–45, 14 % above at D/t 15; DNV ovality floor 0.5 % adds 13 % margin at 0.25 % ovality |
| 24 | [Rotating steel disc: centrifugal stresses and Campbell diagram (critical speeds) vs. closed form and Ritz](Case24_RotatingDisc_Campbell/) | Stresses of a spinning disc (free and clamped bore) vs. the closed form; natural frequencies 0–10 500 rpm with stress stiffening vs. a Rayleigh-Ritz solution; critical speeds; 3 meshes; NLGEOM=NO pitfall | Stresses within 0.2 %, frequencies within 0.5 %, critical speeds within 0.6 % (lowest 4720 rpm, n = 2); without NLGEOM the first critical speed comes out 35 % too low |

### ANSYS

| # | Case | What is checked | Result |
|---|------|-----------------|--------|
| 05b | [Bolted L-flange with a solid bolt: bolt force, bolt bending and fatigue](Case05b_BoltedFlange_ANSYS/) | Case 05 again with a solid bolt, contact with friction and preload (SOLID186) vs. Abaqus and CalculiX; flat flange / 2 mm gap; bolt life with and without bending; mesh check | Bolt force within 1.2 % (flat) and 1.9 % (gap) of Abaqus. With the bolt bending included, the calculated bolt life is 3 to 5 times shorter for wall forces of 800 to 1200 kN |
| 06b | [Welded tubular T-joint: hot-spot stress with a solid ANSYS model, and a correction of Case 06](Case06b_TJoint_ANSYS_Solid/) | Hot-spot stress of a solid T-joint with weld (SOLID186) vs. the Efthymiou equations, Abaqus and CalculiX; chord wall under the brace open / intact; weld shape; mesh check | The hole in the Case 06 model was the main cause of the high brace saddle: 1.62 × the equation with the hole (Abaqus 1.63), 1.09 × with the wall intact; brace crown 0.60 × |
| 25 | [Satellite equipment bracket: natural frequencies, random vibration and mass reduction](Case25_SatelliteBracket_ANSYS/) | Natural frequencies and random vibration (NASA GSFC-STD-7000B qualification level) of an own bracket design with a 5 kg unit (SOLID187); 72 designs searched in CalculiX, start and light design solved in ANSYS; Miles' equation; mesh check | Bracket 68 % lighter (757 → 240 g); 3-sigma stress 216 MPa, limit 234 MPa; CalculiX within 2 %; Miles' equation 15–60 % too high here |
| 26 | [Gear tooth contact: contact pressure, load sharing and tip relief](Case26_GearContact_ANSYS/) | FZG type C test gears (2D, PLANE183 with contact elements), 33 positions of one tooth pair, with and without tip relief; Hertz formula, root stress formula of the ISO 6336-3 type, own finite element code | Pitch point pressure within 0.9–3.6 % of Hertz; tip corners without relief: more than twice the Hertz pressure (no fixed value); relief removes these peaks, root stress 5–6 % higher |
| 27 | [Spinning rotor: whirl speeds, critical speeds and unbalance](Case27_Rotor_ANSYS/) | Rotor of Nelson & McVaugh (1976) on two bearings: beam model (BEAM188) and 3D solid model (SOLID186), 0–100,000 rpm with gyroscopic effect; unbalance response; own Python rotor program | Published critical speeds within 1 %; own program within 0.05 %; 3D solid 1–7 % lower whirl speeds because of the sharp shaft steps |
| 28 | [Fatigue crack growth in a plate with holes](Case28_CrackGrowth_ANSYS/) | Curved crack paths in 3D with ANSYS SMART (SOLID187, new mesh in every step) for three start positions; tests by D. Wagner; own 2D Python crack program | Two of three plates end at the hole seen in the test; the third passes just above it; ANSYS and Python paths within 0.5 mm, KI within 5 % |
| 29 | [Thermal ratcheting of a pressure tube (Bree diagram)](Case29_ThermalRatcheting_ANSYS/) | 90 tubes in one model (PLANE183): constant pressure, 30 cycles of temperature difference through the wall, no hardening; classic Bree limit; own Python program | ANSYS and Python agree for all 90 tubes (43 grow, 47 stop); a closed tube takes about 23 % more than the classic limit |

### LS-DYNA

| # | Case | What is checked | Result |
|---|------|-----------------|--------|
| 10b | [Monopile tubes in axial compression: LS-DYNA vs. Abaqus solver cross-check (EN 1993-1-6)](Case10b_Tube_Axial_LSDYNA/) | The 15 axially compressed tubes of Case 10 (D/t 80–240, perfect and with weld dents) with a second solver, against Abaqus and EN 1993-1-6:2007 | Peak force within −0.1 % to +1.1 % of Abaqus for all 15 tubes; class C dent at D/t 80 again exactly at the code value |
| 12 | [Crashworthiness: axial crushing of square steel tubes in LS-DYNA, validated against 6 tests](Case12_Tube_Crush/) | Peak and mean crushing force vs. 6 published tests (Park, Cho & Kim 2022); corner rounding and cold-formed corner strength | Mean force 6–17 % below the tests with the realistic model; the simple model matched better partly because errors cancel |
| 12b | [Tube crushing in LS-DYNA: trigger imperfection and where the folds start](Case12b_Tube_Crush_Trigger/) | Where the folds start, compared with the test photos | Folds now start at the top as in the tests, peak force within 4 %; mean force still 6–21 % low |
| 12c | [Tube crushing in LS-DYNA: effect of the steel curve after the tensile strength](Case12c_Tube_Crush_SteelCurve/) | Steel that keeps hardening at large strains instead of a flat curve (4 of the 6 tubes) | Mean force changes by only −0.2 % to +1.0 %: the steel curve is not the cause of the 6–18 % gap to the tests |
| 13 | [Ship impact on an offshore wind monopile: denting in LS-DYNA vs. DNV-RP-C204](Case13_Monopile_Dent/) | Dent depth vs. the DNV-RP-C204 denting curve; tube length; the real IEA 15 MW monopile | Short tube within about 15 % of DNV; a long free tube dents up to 2 times deeper; real monopile −8 % to +7 % for 11–25 MJ |
| 13b | [Ship impact on a monopile in LS-DYNA: mesh convergence of the dent](Case13b_Dent_MeshCheck/) | Case 13 dent with elements of half and a quarter of the size | The 11 MJ dent changes by only 0.2–0.3 %; the finest mesh shows an inward snap just beyond the design dent (open point) |
| 13c | [Ship impact on the IEA 15 MW monopile in LS-DYNA: strain-rate effect (Cowper–Symonds)](Case13c_Impact_StrainRate/) | Same impact with Cowper–Symonds strain-rate hardening | Dent only 2–4 % smaller: the results without it are slightly on the safe side |
| 17 | [Ship impact on the IEA 15 MW monopile in LS-DYNA: deformable bow and shared energy (DNV-RP-C204)](Case17_Monopile_DeformableBow/) | Rigid, strong and soft steel bow against the IEA 15 MW monopile, 11 and 24.75 MJ (shared-energy design, DNV-RP-C204) | A soft bow takes 47–69 % of the energy and caps the force at about 10–11 MN: the dent is 25 % (11 MJ) to 49 % (24.75 MJ) smaller; a strong bow acts as a rigid one |
| 18 | [Dropped object on an offshore brace: denting in LS-DYNA vs. DNV-RP-C204](Case18_Brace_DroppedObject/) | Container bottom and pipe dropped on a 1 m tube (D/t 40 and 80) vs. the DNV-RP-C204 denting curve | Tube 4 D long: dent within −12 % to +6 % of DNV in all 12 runs; a 12 D tube dents 9–29 % deeper |

## How the cases are run

Each case is one self-contained folder with the Python scripts, start files (`.bat`) and a README that explains how to run it.
Most scripts run without the Abaqus GUI, for example:

```
abaqus cae noGUI=<script>.py
abaqus python <script>.py
```

For the LS-DYNA cases a Python script writes the keyword file (`.k`), and a `.bat` file runs LS-DYNA R16 (MPP, double
precision). The results are read from the `binout` files with Python (`lasso-python`), and the pictures are drawn
from the `d3plot` files with Python as well.

Results (CSV tables, summaries, charts and pictures) are stored in each case folder. Large Abaqus and LS-DYNA files (`.odb`, `.cae`, `.k`, `d3plot`, `binout`, …) are not stored in this repository.

## Notes

- Abaqus and LS-DYNA were used under university licences for educational, non-commercial work. ANSYS was used with the free Ansys Student version for self-learning.
- All figures and results in this repository are my own. Textbook and paper sources are cited in each case; copyrighted papers are not stored here.

Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation. [LinkedIn](https://www.linkedin.com/in/amer-riaz-ghazi-311440108)
