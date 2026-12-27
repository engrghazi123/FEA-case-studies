# Case 13 – Ship impact on an offshore wind monopile: denting in LS-DYNA vs. DNV-RP-C204

**Status (4 Dec 2026): done.** Step 1 (plain tubes), the length study (S10b, S10c) and step 2 (ship impact on the
real IEA 15 MW monopile) are done; the strain-rate check is in [Case 13c](../Case13c_Impact_StrainRate/), the mesh check
in [Case 13b](../Case13b_Dent_MeshCheck/) (11 MJ dent changes by 0.2–0.3 %) and a ship bow that can crumple in
[Case 17](../Case17_Monopile_DeformableBow/).

**In one sentence:** I pushed a rigid flat plate (a ship side) into 10 m steel tubes in LS-DYNA and compared the force
and the dent with the denting curve of DNV-RP-C204. A short tube (4 D, ends 2 D from the dent) agrees with the curve
within about 15 % at the design energy. A long tube, far from any stiff part, dents up to **twice as deep**. On the
**real IEA 15 MW monopile** (seabed 3 D below, flange 1.5 D above the impact) the dent is again close to the DNV value:
**−8 % to +7 %** for 11–25 MJ.

![Dent from 11 MJ against tube length](figures/chart_S10c_length_11MJ.png)

---

## 1. Why this problem

Offshore wind monopiles are hit by service vessels. DNV-OS-A101 (July 2026, Sec. [4.3]) asks for a design collision
of a 5000 t supply vessel at 2 m/s, with 10 % added mass for a bow impact (11 MJ) and 40 % for a sideways impact
(14 MJ). DNV-RP-C204 (October 2010), Sec. 3.6, gives a simple curve for the force needed to dent a tube:

$$\frac{R}{R_c} = k\,c_1\left(\frac{w_d}{D}\right)^{c_2}, \qquad R_c = f_y\,\frac{t^2}{4}\sqrt{\frac{D}{t}}, \qquad
c_1 = 22 + 1.2\,\frac{B}{D}, \qquad c_2 = \frac{1.925}{3.5 + B/D}$$

($w_d$ = dent depth, $B$ = width of the contact, $k = 1$ here: no axial force; the curve is not to be used below
$w_d/D = 0.05$). The energy absorbed up to a dent $w_d$ is the area under this curve. Monopiles are much larger and
thinner (D = 10 m, D/t 80–240) than the jacket braces this section of the RP has in mind, so I check the curve with FE.

## 2. The model (LS-DYNA R16.2, explicit, fully scripted in Python)

**Step 1 and the length study (plain tubes):**
- Tube D = 10 m (mid-surface radius 5000 mm), D/t = 80 / 160 / 240 (t = 125 / 62.5 / 41.7 mm), the Case 10 tubes;
  steel perfectly plastic, $f_y$ by plate thickness (EN 10025-2: 295 / 335 / 335 MPa), no strain-rate effect.
- Quarter model (two symmetry planes: the plane of the push and mid-length), both tube ends fully fixed, tube length
  L = 4 D (step 1), 8, 12, 16 and 24 D (S10b, S10c).
- Shells ELFORM 2, 5 points through the thickness, hourglass type 4; square elements $h = 0.172\sqrt{R\,t}$
  (136 / 96 / 78 mm). One check with ELFORM 16.
- Rigid flat plate, 1.2 D wide, B = 0.25 / 0.5 / 1.0 D high, at mid-length, pushed in at 2.5 m/s (ramped in 0.1 s)
  up to a dent of 0.25 D. Contact surface to surface, friction 0.1 (my pick).
- **Dent depth** = plate movement − movement of the back of the tube at the same height.

## 3. Step 1: plain tube, 4 D long (10 runs)

FE force divided by the DNV curve, and the dent from 11 MJ:

| D/t | B/D | FE / DNV at $w_d/D$ = 0.05 | 0.10 | 0.20 | Dent from 11 MJ: FE / DNV (mm) |
|---|---:|---:|---:|---:|---|
| 80 | 0.25 | 1.04 | 1.27 | 1.43 | 413 / 385 (1.07) |
| 80 | 0.5 | 1.06 | 1.27 | 1.52 | 356 / 351 (1.01) |
| 80 | 1.0 | 1.06 | 1.35 | 1.64 | 282 / 296 (0.95) |
| 160 | 0.25 | 0.85 | 1.20 | 1.61 | 792 / 704 (1.12) |
| 160 | 0.5 | 0.85 | 1.28 | 1.68 | 731 / 649 (1.12) |
| 160 | 1.0 | 0.85 | 1.30 | 1.76 | 639 / 561 (1.14) |
| 240 | 0.25 | 0.73 | 1.21 | 1.74 | 1118 / 1053 (1.06) |
| 240 | 0.5 | 0.74 | 1.23 | 1.78 | 1050 / 979 (1.07) |
| 240 | 1.0 | 0.77 | 1.24 | 1.96 | 946 / 859 (1.10) |

- Shallow dents: the FE force is below the curve for the thin tubes (0.73–0.85). Deep dents: well above (up to 1.96 ×).
- At the design energy (11 MJ) the two balance out: the FE dent is within −5 % to +14 % of the DNV dent.
- ELFORM 16 (fully integrated) instead of ELFORM 2: +2 to +3 % force (D/t 160, B = 0.5 D).

## 4. Length study (S10b + S10c, 10 runs, B = 0.5 D)

The high force at deep dents in step 1 looked like an effect of the fixed ends, only 2 D from the dent. So the same
tubes were made longer.

![A longer tube dents much more easily](figures/chart_S10b_length.png)

**Force for a dent of 0.10 D (MN):**

| D/t | 4 D | 8 D | 12 D | 16 D | 24 D | DNV |
|---|---:|---:|---:|---:|---:|---:|
| 80 | 97.9 | 63.3 | 56.6 | 54.2 | – | 76.9 |
| 160 | 39.5 | 20.6 | 14.2 | 12.2 | 13.3 | 30.9 |
| 240 | 20.8 | 9.9 | 5.9 | 5.1 | – | 16.8 |

**Dent from 11 MJ, FE / DNV:**

| D/t | 4 D | 8 D | 12 D | 16 D | 24 D | DNV dent |
|---|---:|---:|---:|---:|---:|---:|
| 80 | 1.01 | 1.25 | 1.30 | 1.32 | – | 351 mm |
| 160 | 1.12 | 1.49 | 1.75 | 1.84 | 1.84 | 649 mm |
| 240 | 1.07 | 1.44 | 1.77 | 1.95 | – | 979 mm |

- With the fixed ends further away, the tube flattens over a much longer length (ovalling), so it gives way more easily.
  The cross-sections show it (D/t 160, when 11 MJ has been absorbed): the 4 D tube loses 747 mm of height at the dent,
  152 mm 1 D away and nothing at the fixed end 2 D away; the 16 D tube loses 1198 mm at the dent, 614 mm 1 D away and
  still 391 mm 2 D away, and its sides bulge out.

![Cross-sections: 4 D against 16 D tube](figures/chart_S10_cross_sections.png)

| 4 D tube: dent 747 mm | 16 D tube: dent 1198 mm |
|---|---|
| ![Dent of the 4 D tube at 11 MJ, plastic strain](figures/pic_S10_dent_4D_11MJ.png) | ![Dent of the 16 D tube at 11 MJ, plastic strain](figures/pic_S10_dent_16D_11MJ.png) |

Plastic strain at 11 MJ (D/t 160). The pattern at the dent is the same in both tubes:
plastic hinge lines along the two plate edges (up to about 8 %), a yielded ring around the flattened patch, and small
yielded spots further along the top of the tube where the whole tube flattens.
- The answer settles at about 12 D for D/t 80 and 16 D for D/t 160 (16 D and 24 D give the same dent). D/t 240 still
  grows a little at 16 D.
- **Far from stiff parts, the tube dents 1.3 times (D/t 80) to almost 2 times (D/t 240) as deep as the DNV curve says.**
- So the result depends on where the stiff parts (seabed, flange, stiffener rings) are. A plain tube is not enough:
  step 2 models the real monopile.

## 5. Step 2: ship impact on the IEA 15 MW monopile (3 runs, 3 Dec 2026)

- Monopile of the IEA-15-240-RWT (monopile version, geometry from Case 03): full 360° shell from the seabed
  (z = −30 m, fixed) to the flange (z = +15 m), 9 cans with walls of 55.3 to 41.1 mm, 232 704 shells. At the waterline
  t = 43.5 mm (D/t ≈ 230).
- At z = +15 m: a stiff flange ring (rigid body) carrying the transition piece (100 t) and the whole tower as elastic
  beam elements, with the rotor and nacelle (1017 t) at the top.
- Ship: a rigid plate 0.5 D high and 1.2 D wide at the waterline, with the ship mass (incl. added mass) and a starting
  speed; the ship does not deform (all the energy goes into the monopile, conservative).
- Left out on purpose: gravity, water added mass on the monopile, soil below the seabed, rotary inertia of the rotor.

| Run | Ship | Energy | DNV dent (t = 43.5 mm) |
|---|---|---:|---:|
| IMP_BOW_11MJ | 5500 t (5000 t + 10 %), 2 m/s | 11.0 MJ | 937 mm |
| IMP_SIDE_14MJ | 7000 t (5000 t + 40 %), 2 m/s | 14.0 MJ | 1103 mm |
| IMP_BOW_25MJ | 5500 t, 3 m/s | 24.75 MJ | 1620 mm |

**Results** (`results_S10s2/S10_step2_results.csv`):

| Run | Energy | Deepest dent, FE | DNV dent | FE / DNV | Peak force | Ship stops at |
|---|---:|---:|---:|---:|---:|---:|
| Bow | 11.0 MJ | 1006 mm | 937 mm | 1.07 | 21.2 MN | 0.82 s |
| Sideways | 14.0 MJ | 1124 mm | 1103 mm | 1.02 | 23.7 MN | 0.93 s |
| Bow, 3 m/s | 24.75 MJ | 1486 mm | 1620 mm | 0.92 | 29.7 MN | 0.84 s |

![Step 2: force against dent, FE and DNV](figures/chart_S10_step2_force_dent.png)

![Step 2: the whole monopile at the deepest dent (bow, 11 MJ)](figures/pic_S10_step2_whole_11MJ.png)

![Step 2: the dent at the waterline, plastic strain](figures/pic_S10_step2_dent_11MJ.png)

Video of the impact (bow, 11 MJ, true scale): [`figures/video_monopile_dent.mp4`](figures/video_monopile_dent.mp4) (15 s).

Pictures at 0.85 s (deepest dent, bow 11 MJ), seabed at the bottom, flange at the top: plastic hinge lines along the
upper and lower edges of the ship plate (largest plastic strain 0.15), yielded zones at the sides of the dent, and a
yielded patch just below the rigid flange ring.

- **The real monopile behaves like the short tube of step 1, not like the long tubes.** The seabed (3 D below) and the
  flange (1.5 D above) stop the tube from flattening over a long length, so the dent stays within −8 % to +7 % of the
  DNV value.
- The three force–dent curves lie on top of each other: ship mass and speed do not change how the monopile resists,
  only how far the dent goes.
- Where the energy goes (at the deepest dent, bow 11 MJ): 65 % into the dented zone (z −10 to +10 m), 17 % into the can
  just below the flange, 4 % into the can at the seabed, 1 % into the tower, and the rest (about 13 %) into the other cans.
  The share below the flange depends on the stiff flange ring assumed here (my pick).
- After the deepest point the ship bounces back at 0.7–1.1 m/s (elastic energy given back by the structure).
- The permanent dent, measured on the monopile itself at 1.2 s (the ship has left), is about 885 / 1092 / 1337 mm.

**Strain-rate check (Case 13c):** with a Cowper–Symonds strain-rate effect on the steel the dents get only 2–4 % smaller
(11 MJ: 966–987 mm instead of 1006 mm; 24.75 MJ: 1438 mm instead of 1486 mm). See `../Case13c_Impact_StrainRate`.

**Limits:** rigid ship (no energy into the bow, so the dents are upper values), no gravity, no water, no soil below the
seabed, a rigid flange ring, the impact exactly at a can joint (z = 0) with the thinner wall used for DNV.

## 6. Checks

| Check | Result |
|---|---|
| Kinetic / internal energy, step 1 (4 D tubes) | at most 4.1 % (D/t 240 at a dent of 0.05 D); below 1.5 % at 0.1 D and more |
| Kinetic / internal energy, 8–24 D tubes | 18–47 % while the dent is 0.02–0.07 D (not quasi-static: these small-dent forces are not used); from 0.1 D on at most 7 %, except D/t 240 at 16 D (12 %) |
| Hourglass energy | below 0.15 % of the internal energy in all runs |
| Energy ratio | 1.00–1.03 |
| ELFORM 2 against ELFORM 16 | ELFORM 16 gives 2–3 % more force |
| Same post-processing for all steps | the step 1 value (D/t 160, B = 0.5 D: 731 mm against 649 mm) is reproduced exactly |
| Step 2, energy during the impact (0–1.0 s) | energy ratio 1.000 in all 3 runs; total energy constant (11.00 / 14.00 / 24.75 MJ) |
| Step 2, after the impact (free vibration, after about 1.2 s) | the energy balance drifts (energy ratio up to 1.50 at 2.5 s, energy appears in the cans at the seabed and below the flange): the end state of the runs is NOT used; all results are taken at or before the deepest dent |
| Step 2, two ways to measure the dent | at the ship plate and front-to-back of the monopile: within about 75 mm |

## 7. What went wrong on the way

| Problem | Cause | Fix |
|---|---|---|
| Step 2, first test: "item 2 of line is too long" | the ship mass was written into the plate density with 11 characters; the field allows 10 | density written shorter (4.5833e-6); every line of the input checked |
| Step 2: energy grows after the impact | numerical drift in the free vibration after the ship has left | results taken only up to the deepest dent; a cure (damping or fully integrated shells) is not needed for this question |
| LS-PrePost batch crashed on the server | crash while opening the d3plot (server with all cores busy) | pictures made with Python straight from the d3plot files |
| Version 1 (full tube, ELFORM 16) far too slow: about 36 min for 0.12 s | many fully integrated elements | quarter model, ELFORM 2, separate contact part, push at 2.5 m/s: 1–10 min per run |
| "Good" agreement with DNV in step 1 | the fixed ends were only 2 D from the dent | length study S10b, S10c |

## 8. Files

| File | What it does |
|---|---|
| `monopile_dent_k.py` | writes the plain-tube input files; `jobs()` = S10c, `jobs_v3()` = S10b, `jobs_v2()` = step 1 |
| `monopile_impact_k.py` | writes the step 2 input files (ship impact on the IEA 15 MW monopile) |
| `run_S10_*.bat`, `run_S10b_*.bat`, `run_S10c_*.bat`, `run_S10s2_*.bat`, `run_S10_one.bat`, `find_lsdyna.bat` | run the jobs on Windows (MS-MPI, 12 cores per job) |
| `results_S10/S10_step1_results.csv` | step 1: forces, FE / DNV, 11 MJ dents, energy checks |
| `results_S10b/S10b_length_study.csv`, `results_S10c/S10c_length_study.csv` | the length study |
| `results_S10s2/S10_step2_results.csv` | step 2: dents, forces, times |
| `post/post_S10.py` | reads the `binout` files of step 1 and the length study and writes the three tables above |
| `post/post_S10_step2.py` | step 2: dent, force and energy checks from the `binout` files; writes `results_S10s2/S10_step2_results.csv` |
| `post/make_S10_charts.py` | draws the four charts (length study, cross-sections, step 2) from the tables, the `binout` files and, for the cross-sections, the `d3plot` files |
| `post/make_S10_pictures.py` | the plastic-strain pictures straight from the `d3plot` files (Python: lasso-python + pyvista; the quarter models are mirrored to the full tube) |
| `figures/` | the charts, pictures and the video in this README |
| `post/make_S10_carousel.py`, `linkedin/` | four portrait slides (1080 × 1350) and a PDF for a LinkedIn carousel |

To rebuild the tables and figures from the run folders `runs/<job>/` (run from the case folder, Python 3 with numpy, matplotlib,
`lasso-python` and `pyvista`):

```
python post/post_S10.py
python post/post_S10_step2.py
python post/make_S10_charts.py
python post/make_S10_pictures.py
python post/make_S10_carousel.py
```

Large files (`d3plot`, `binout`) are not stored in this repository.

## 9. What AI did and what I did

The LS-DYNA input generators, the run scripts, the post-processing and the charts were written with an AI assistant
(Claude). I chose the questions and the steps, ran every analysis on the servers, and checked the results.

## 10. References

1. DNV-RP-C204, *Design against accidental loads*, October 2010, Sec. 3.6 (denting of tubular members).
2. DNV-OS-A101, *Safety principles and arrangements*, July 2026, Sec. [4.3] (ship collision energies).
3. E. Gaertner et al. (2020). *Definition of the IEA Wind 15-Megawatt Offshore Reference Wind Turbine.* NREL/TP-5000-75698;
   model files: GitHub IEAWindTask37/IEA-15-240-RWT.
4. EN 10025-2, *Hot rolled products of structural steels – Part 2* (yield stress by thickness).

The DNV documents are only cited; no text or figures from them are reproduced here.

*Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation.*
