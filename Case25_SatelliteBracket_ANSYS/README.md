# Case 25 – Satellite equipment bracket in ANSYS: natural frequencies, random vibration and mass reduction

**Question.** How light can an equipment bracket become before the random vibration test breaks a design limit?

**Answer in one line.** From 757 g to 240 g (**68 % lighter**). The highest 3-sigma stress rises from 78 to 216 MPa and stays below the limit of 234 MPa.
The softer bracket also shakes the unit less sideways (25 instead of 37 g rms).

![Stress in both designs](figures/1_stress_start_light.png)

Video, 42 ms of random vibration in slow motion: [`figures/video_random_vibration.mp4`](figures/video_random_vibration.mp4) (14 s).

Self-learning work with Ansys Student 2027 R1. The bracket is my own design, not a real product.

## 1. Model

| Item | Value |
|---|---|
| Bracket | back plate 140 × 120 mm on the satellite panel with four M6 bolts, shelf 140 × 130 mm, two ribs, inner radius 4 mm (**assumed**) |
| Unit | 5 kg box, 100 × 100 × 100 mm, very stiff, on four pads (**assumed**) |
| Material | aluminium 7075-T7351: E = 71.7 GPa, ν = 0.33, 2810 kg/m³, elastic; yield 393 MPa, ultimate 469 MPa |
| Elements | 10-node tetrahedra (SOLID187): 72,017 nodes (start), 59,665 (light), 110,579 (light, fine mesh) |
| Fixed | the washer areas (13 mm) of the four bolts, on the panel side |
| Analysis | 24 natural frequencies, then random vibration (PSD) with all modes and their correlation |
| Damping | 5 % (Q = 10, **assumed**, a common value) |
| Vibration level | NASA GSFC-STD-7000B, Table 2.4-3, qualification: 0.026 g²/Hz at 20 Hz, 0.16 from 50 to 800 Hz, 0.026 at 2000 Hz (14.1 g rms) |

The bracket is shaken in three directions, one after the other: X (sideways), Y (away from the panel), Z (up).

**Design limits**
- 3-sigma von Mises stress at most 234 MPa = 469 / 2.0 (ECSS-E-ST-32-10C Rev.2: ultimate factor for metal satellite parts verified by analysis only).
  The yield check, 393 / 1.25 = 314 MPa, is less strict.
- First natural frequency at least 150 Hz and walls at least 2 mm (**assumed** project limits).

## 2. How the light design was found

![Design search](figures/2_design_search.png)

- 72 designs were solved in CalculiX. They differ in six sizes: thickness of the back plate, shelf and ribs, and frame width round the three kinds of windows.
- A fitted model of these results pointed to the light area. A few rounded designs there were checked with a finer mesh, and one was chosen:
  all walls 2.5 mm, frames 8 mm (plates) and 15 mm (ribs).
- One design of the search was lighter (212 g), but its ribs were only 1.75 mm thick.
- The chosen design is a good one from this search, not a proven best one.

## 3. Results from ANSYS

| | Start design | Light design |
|---|---|---|
| Bracket mass | 757 g | **240 g** |
| First three natural frequencies | 402 / 736 / 1075 Hz | 192 / 341 / 434 Hz |
| Unit acceleration X / Y / Z | 37.4 / 21.8 / 24.0 g rms | 25.4 / 18.3 / 26.1 g rms |
| Highest 3-sigma stress X / Y / Z | 78 / 63 / 53 MPa | **216** / 158 / 143 MPa |

![Acceleration spectrum of the unit](figures/3_unit_spectrum.png)

- Sideways (X) is the worst direction for the stress. The highest stress of the light design is at the upper corner of the rib window, close to the back plate.
- The light bracket moves the main sideways mode from 736 to 341 Hz. Less of the vibration then reaches the unit in X (−32 %) and Y (−16 %).
  In Z it is 9 % more.

![Mode shapes](figures/5_mode_shapes.png)

## 4. Miles' equation against the full calculation

Miles' equation, √(π/2 · f · Q · PSD), is the usual quick estimate. It uses one natural frequency.

![Miles against ANSYS](figures/4_miles.png)

- With the main mode of each direction it is on the safe side in all six cases, but **15 to 60 % too high**.
- It treats the whole unit as moving in that one mode. In Y and Z the mass is shared between two or more modes, so the error is largest there.

## 5. Checks

| Check | Result |
|---|---|
| Finer mesh (59,665 → 110,579 nodes), light design | stress X / Y / Z 213.5 / 162.5 / 147.8 instead of 215.7 / 158.1 / 142.9 MPa (at most 3.4 % change), first frequency −0.5 % |
| CalculiX with the same mesh (modes) + random vibration sum in Python | frequencies and g rms the same to three digits, highest stress within 2 % |
| Random vibration sum on one mass and spring | within 0.01 % of the exact answer |
| Input spectrum | adds up to 14.14 g rms (standard: 14.1) |
| 24 modes | carry 96 to 99 % of the total mass (bracket and unit) |

**Limits of this study.** The bolts were not checked. The stress is not read next to the washers and unit pads, because the model is glued there (grey in the picture).
No fatigue, no quasi-static launch load, no shock. The panel is rigid. A real design also needs these checks.

## 6. Files

| File | What it is |
|---|---|
| `make_bracket_mesh.py`, `make_run_files.py`, `make_meshes.bat` | geometry and mesh (needs gmsh, numpy) and the ANSYS input files |
| `run_L28_TEST.bat`, `run_L28.bat` | run the small test / the nine ANSYS jobs |
| `results_ansys/`, `results_summary.csv` | result tables and spectra from ANSYS; summary with Miles' equation |
| `make_figures.py` | charts 2 to 4 from these tables |
| `post_modes.py`, `make_pictures.py` | pictures 1 and 5 and the video; they need the ANSYS `.rst` files, which are not stored here |
| `calculix_check/` | CalculiX modes and random vibration sum, all 72 designs, expected values |

## 7. How I worked

The scripts, the mesh, the design search, the CalculiX check and the charts were made with an AI assistant (Claude). I ran the ANSYS jobs.

## References

- NASA GSFC-STD-7000B (2021), Table 2.4-3: https://standards.nasa.gov/sites/default/files/standards/GSFC/B/0/gsfc-std-7000b_signature_cycle_04_28_2021_fixed_links.pdf
- ECSS-E-ST-32-10C Rev.2 (2019), section 4.3.2: https://ecss.nl/wp-content/uploads/2019/05/ECSS-E-ST-32-10C_Rev.2(15May2019).pdf
- 7075-T7351 strength (lower end of a supplier's range): https://nationalaa.com/7075-t7351-aluminum-plate-temper-physical-and-mechanical-properties-explained/
