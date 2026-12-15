# Case 12 – Crashworthiness: axial crushing of square steel tubes in LS-DYNA, validated against 6 tests

**Status (4 Dec 2026): done**, including the follow-up Case 12b (S16): with a top "trigger" imperfection the folds start
at the pushed end as in the tests and the peak force is within 4 %, but the mean force stays 6–21 % below the tests.

**In one sentence:** I crushed 6 square steel tubes in LS-DYNA and compared the force with published tests
(Park, Cho & Kim 2022). The simple model with sharp corners and hardening steel matches the mean force within 3–17 %.
But the more realistic model with rounded corners is 12–23 % low, so part of the first match comes from errors that cancel out.
Giving the rounded corners their real, stronger cold-formed yield (S9c) brings the model back to 6–17 % low: it closes only part of the gap.

![Mean crushing force, FE / test](figures/chart_S9_mean_force.png)

---

## 1. Why this problem

Thin-walled tubes that fold under axial load absorb impact energy: crash boxes in cars, ship-collision absorbers,
energy-absorbing parts of offshore structures. The useful number is the **mean crushing force** $P_m$: the average force
while the tube folds, so that the absorbed energy is $E = P_m \cdot s$ for a crush length $s$. This is my first
LS-DYNA case. The goal is to see how close an explicit shell model gets to real tests, and which modelling choices matter.

## 2. The tests (benchmark)

Y.I. Park, J.-S. Cho, J.-H. Kim (2022). *Numerical and Experimental Investigation of Quasi-Static Crushing Behaviors of
Steel Tubular Structures.* Materials 15(6), 2107. Open access (CC BY 4.0).

| Tube | Width b (mm) | Wall t (mm) | Yield (MPa) | Tensile (MPa) | Test peak $P_u$ (kN) | Test mean $P_m$ (kN) |
|---|---:|---:|---:|---:|---:|---:|
| US1 | 100 | 2.2 | 286.1 | 351.9 | 231.3 | 60.6 |
| US2 | 100 | 2.8 | 310.8 | 363.3 | 337.1 | 101.0 |
| US3 | 100 | 3.0 | 299.3 | 351.2 | 361.6 | 106.2 |
| US4 | 100 | 4.2 | 366.8 | 450.8 | 626.0 | 271.6 |
| US5 | 75 | 2.1 | 328.5 | 399.4 | 193.1 | 59.0 |
| US6 | 75 | 3.2 | 427.6 | 477.2 | 404.7 | 148.4 |

All tubes are 450 mm long, cold-formed steel (ASTM A500 Grade A), crushed slowly (0.05 mm/s) between flat plates.

**Hand check (Abramowicz & Jones 1984)** for a square tube:

$$P_m = 13.06\,\sigma_0\,t^{5/3}\,b^{1/3}, \qquad \sigma_0 = \tfrac{1}{2}(\sigma_y + \sigma_u)$$

## 3. The model (LS-DYNA R16.2, explicit, fully scripted in Python)

- Square tube, mid-surface width $b - t$, 450 mm long; shells ELFORM 16 (fully integrated), 5 points through the
  thickness, 5 mm elements (as in the paper), hourglass type 8.
- Small starting dent: the local buckling shape of a square tube written into the nodes, amplitude
  $0.1\,\beta^2 t$ with $\beta = (b/t)\sqrt{\sigma_y/E}$ (the paper's rule).
- Steel, two versions:
  - **PP** = perfectly plastic at the yield stress (the paper's chosen model);
  - **HD** = with hardening (my reconstruction from the paper's tensile strength and strain at tensile strength:
    true stress $\sigma_u(1+e_u)$ at plastic strain $\ln(1+e_u) - \sigma_{true}/E$).
- Bottom end fixed; top end pushed down 300 mm at 1 m/s (ramped in 10 ms). The force is read from the fixed end, and the
  mean force over 295 mm of crushing.
- Contact: automatic single surface, friction 0.08 (paper). Units: tonne, mm, s, N, MPa.

**Why 1 m/s and not 0.05 mm/s:** an explicit model of the real test speed would take years of computer time. The steel
has no strain-rate effect in the model, so the only question is inertia. The kinetic energy stays below 1 % of the
internal energy in every run that ended normally, so the push is slow enough.

## 4. Results

### 4.1 S9: sharp corners, two steel models (12 runs)

| Tube | Test $P_m$ | PP (kN) | HD (kN) | HD / test | A&J 1984 (kN) | Test $P_u$ | HD $P_u$ (kN) |
|---|---:|---:|---:|---:|---:|---:|---:|
| US1 | 60.6 | 48.8 | 58.6 | 0.97 | 72.0 | 231.3 | 195.8 |
| US2 | 101.0 | 86.6 | 92.6 | 0.92 | 113.6 | 337.1 | 309.1 |
| US3 | 106.2 | 93.8 | 99.9 | 0.94 | 123.0 | 361.6 | 330.5 |
| US4 | 271.6 | 186.9 * | 226.4 | 0.83 | 270.9 | 626.0 | 584.3 |
| US5 | 59.0 | 48.3 | 56.2 | 0.95 | 69.0 | 193.1 | 184.6 |
| US6 | 148.4 | 126.2 | 143.6 | 0.97 | 173.1 | 404.7 | 388.7 |

\* US4 PP has an energy error at the end (energy ratio up to 1.10, negative contact energy); its value is less reliable.

- **Hardening matters:** the perfectly plastic model is 12–31 % below the tests, the hardening model 3–17 % below.
- **Peak force:** 4–15 % below the tests (the real tubes have extra strength and some end effects that the model does
  not have).
- **The hand formula** is 0–19 % above the tests.

### 4.2 S9b: rounded corners, soft contact, finer mesh (9 runs)

**Rounded corners** (outer radius 2 t, my pick: a common value for cold-formed hollow sections), hardening steel:

| Tube | Test $P_m$ | Sharp (S9) | Rounded (S9b) | Rounded vs sharp |
|---|---:|---:|---:|---:|
| US1 | 60.6 | 58.6 (−3 %) | 53.6 (−12 %) | −8.7 % |
| US2 | 101.0 | 92.6 (−8 %) | 85.7 (−15 %) | −7.5 % |
| US3 | 106.2 | 99.9 (−6 %) | 92.7 (−13 %) | −7.2 % |
| US4 | 271.6 | 226.4 (−17 %) | 210.2 (−23 %) | −7.2 % |
| US5 | 59.0 | 56.2 (−5 %) | 50.5 (−14 %) | −10.1 % |
| US6 | 148.4 | 143.6 (−3 %) | 130.9 (−12 %) | −8.8 % |

**Soft contact** (SOFT = 1) did not fix the perfectly plastic runs: US6 gave the same mean force (125.7 against
126.2 kN) with a worse energy balance (ratio up to 1.22), and US4 became unstable at 137 mm. The S9 runs stay.

**Finer mesh (2.5 mm, US1, perfectly plastic):** valid up to 150 mm of crushing (then the run failed). Mean force over
150 mm: 43.9 kN against 47.2 kN with the 5 mm mesh (−7 %); peak force the same (195 kN). So the 5 mm mesh is a little
too strong.

### 4.3 S9c: rounded corners with stronger cold-formed corners (6 runs)

The corners of a cold-formed tube are stronger than the flat sides (cold work), but the model gives them the flat-side
yield. S9c gives the corner zone (corner arc + 2 t of each flat side, my pick) a higher yield, chosen so that the average
yield of the section equals the EN 1993-1-3 value for cold-formed sections:

$$f_{ya} = f_{yb} + (f_u - f_{yb})\,\frac{k\,n\,t^2}{A_g}, \qquad k = 7,\ n = 4$$

This gives a corner yield of 353–490 MPa (average +3.7 to +7.3 %). The rest of the model is the S9b rounded-corner
model with hardening (jobs `US*_HD_R2C`). All 6 runs ended normally.

| Tube | Test mean force (kN) | S9b rounded (kN) | S9c rounded + strong corners (kN) | S9c / test | S9c vs S9b | S9c peak force / test |
|---|---:|---:|---:|---:|---:|---:|
| US1 | 60.6 | 53.6 | 56.8 | −6.2 % | +6.1 % | −14.5 % |
| US2 | 101.0 | 85.7 | 87.5 | −13.4 % | +2.1 % | −7.9 % |
| US3 | 106.2 | 92.7 | 90.3 | −15.0 % | −2.6 % | −8.0 % |
| US4 | 271.6 | 210.2 | 226.3 | −16.7 % | +7.6 % | −3.0 % |
| US5 | 59.0 | 50.5 | 53.8 | −8.9 % | +6.4 % | −2.9 % |
| US6 | 148.4 | 130.9 | 135.2 | −8.9 % | +3.3 % | −3.5 % |

Mean force = crushing energy divided by the crushing length (the runs stop at 294.9 mm). The stronger corners raise the mean force by up to 7.6 % (US3 drops by
2.6 %: it folds differently, see 4.4). The model is still 6–17 % below the tests.

### 4.4 Pictures of the folds (S9c model)

All 6 tubes after 295 mm of crushing (colour = plastic strain, grey = no plastic strain):

![The 6 tubes after 295 mm of crushing](figures/pic_S9c_folds_all.png)

Tube US1 step by step:

![Tube US1 at 0, 67, 151, 223 and 295 mm of crushing](figures/pic_S9c_US1_stages.png)

- The tubes fold in rings of folds, as in the tests.
- In the model the first fold does not form at the pushed end: for US1 it forms near mid-height, and the next folds
  form above and below it. Where the folds sit differs from tube to tube (US6 folds at the top, US4 at the bottom,
  US5 in the lower two thirds).
- **US4** (the thickest tube, 4.2 mm) folds only in its lower half, in tight folds, while its upper part only bulges.

Tube US3 with and without the stronger corners:

![US3: rounded corners (S9b) against rounded and stronger corners (S9c)](figures/pic_S9_US3_R2_vs_R2C.png)

- With the stronger corners US3 makes **3 folds and a bulge at the top instead of 4 folds**. A different fold pattern
  is the likely reason why its mean force goes down a little (−2.6 %) while the other tubes go up.

### 4.5 Compared with the test photos

The paper shows photos of the tests: tube US1 at 8 stages of crushing next to the authors' own Abaqus model
(Park et al. 2022, Fig. 27), and the crushed tube US4 (Fig. 28). Open access (CC BY 4.0):
https://www.mdpi.com/1996-1944/15/6/2107

| | Test (photos in the paper) | My LS-DYNA model (S9c) |
|---|---|---|
| Where the first fold forms (US1) | at the top, the end that is pushed | near mid-height |
| How the folds grow (US1) | one after the other, from the top down; the lower part stays straight | above and below the first fold |
| US4 at the end | folded over its whole crushed height, about 4 even folds | folds only in the lower half; the upper part only bulges |
| The paper's own Abaqus model | starts at the top, like the test | – |

**So the shape is not right yet, although the forces are within 6–17 %.** In the test the folds start at the pushed end
and stack neatly; in my model they start where the starting imperfection happens to win, often in the middle, and
some parts of the tube only bulge instead of folding. A bulge takes less energy than a fold, which fits a mean force
that is too low.

The likely cause is the **starting imperfection**: I wrote the same small wave (5 half-waves, the same size everywhere)
along the whole tube, while the paper used the computed first buckling shape. With the same size everywhere, nothing
tells the tube to start folding at the top. **Follow-up done (Case 12b, run S16, 4 Dec):** with the imperfection at full size only in the top half-wave (a quarter
elsewhere) the folds start at the pushed end and stack downwards, as in the tests, and US4 folds in even rings from the
top. The peak force is now within −4 % to +2 % of the tests (S9c: −15 % to −3 %). **But the mean force hardly changes**
(−5 % to +4 % against S9c; still 6–21 % below the tests). So the fold position was not the cause of the low mean force.
Details and pictures: `../Case12b_Tube_Crush_Trigger`.

## 5. What it means

1. **Hardening is needed** for the mean force; the paper's perfectly plastic choice is 12–31 % low in my model.
2. **The good match of the simple model is partly luck.** Rounded corners (closer to the real tube) lower the force by
   7–10 %, and a finer mesh lowers it by about 7 %. Something the model leaves out must add strength. The most likely
   candidate was the stronger cold-formed corners. **S9c shows they explain only part of the gap**: the model with
   rounded and stronger corners is still 6–17 % low. The rest may come from the real corner radius and the welded seam,
   or from the steel curve (built only from the yield strength, tensile strength and uniform
   elongation of each tube). It is not the test speed: the
   tests were quasi-static. A finer mesh would make the gap larger, not smaller.
3. **US4 (the thickest tube) is always the furthest off** (17–23 % low). The pictures show why it is different: it
   folds only in its lower half, in tight folds, and the upper part only bulges.
4. **Fold shape:** in S9c the folds started in the middle, not at the pushed end as in the tests (4.5). A top trigger
   (Case 12b) fixes the shape and the peak force, but not the mean force: the remaining gap must come from the steel
   curve at large strains, the real corner radius or the weld seam, not from where the folds start.
5. **The fold pattern matters for the force.** Small changes in the model (corner strength) can change the number
   and the place of the folds (US3), and with them the mean force by a few per cent.

## 6. Checks

| Check | Result |
|---|---|
| Kinetic / internal energy | below 1 % in all S9 and S9b runs that ended normally (largest: US4 PP, 0.75 %); below 0.2 % in all S9c runs |
| Hourglass energy | zero (fully integrated shells, ELFORM 16) |
| Energy ratio | 1.000–1.005 for the hardening runs (S9c: 0.999–1.000); up to 1.10 for US4 PP (noted) |
| Contact (sliding) energy | −1.4 to −4.2 % of the internal energy for the rounded-corner runs (S9c: −1.7 to −3.4 %) |

## 7. What went wrong on the way

| Problem | Cause | Fix |
|---|---|---|
| First test run stopped with an error | cards 3 and 4 of MAT_024 and card 3 of the contact had been left out | restored; LS-DYNA needs these cards even when empty |
| US1 2.5 mm mesh stopped at 97 mm (S9) and 159 mm (S9b) | the time step collapsed / out-of-range rotations in strongly folded small elements | result used only up to 150 mm |
| US4 PP energy error | negative contact energy in the last folds | soft contact tried (S9b): did not help; value marked |

## 8. Files

| File | What it does |
|---|---|
| `tube_crush_k.py` | writes the LS-DYNA input files (`runs/<job>/<job>.k`); `jobs()` = S9c, `jobs_v3()` = S9b, `jobs_v2()` = S9 |
| `run_S9_*.bat`, `run_S9b_*.bat`, `run_S9c_*.bat`, `run_S9_one.bat`, `find_lsdyna.bat` | run the jobs on Windows (MS-MPI, 12 cores per job) |
| `results_S9/S9_results.csv` | S9 peak and mean forces, hand check, energy ratios |
| `results_S9b/S9b_results.csv` | S9b: rounded corners, soft contact, mesh check |
| `results_S9c/S9c_results.csv` | S9c: rounded corners with stronger cold-formed corners (forces and energy checks) |
| `post/post_S9.py` | reads the `binout` files of all runs and writes the three result tables |
| `post/make_S9_chart.py` | draws the chart above from the three tables |
| `post/make_S9_pictures.py` | the three pictures of the folds, straight from the `d3plot` files (Python: lasso-python + pyvista) |
| `figures/` | the chart and the pictures in this README |

To rebuild the tables, the chart and the pictures from the run folders `runs/<job>/` (run from the case folder, Python 3 with numpy,
matplotlib, `lasso-python` and `pyvista`):

```
python post/post_S9.py
python post/make_S9_chart.py
python post/make_S9_pictures.py
```

Large files (`d3plot`, `binout`) are not stored in this repository.

## 9. What AI did and what I did

The LS-DYNA input generator, the run scripts, the post-processing and the charts were written with an AI assistant
(Claude). I chose the benchmark and the steps, ran every analysis on the servers, and checked the results.

## 10. References

1. Y.I. Park, J.-S. Cho, J.-H. Kim (2022). Materials 15(6), 2107. https://doi.org/10.3390/ma15062107 (CC BY 4.0).
2. W. Abramowicz, N. Jones (1984). *Dynamic axial crushing of square tubes.* International Journal of Impact
   Engineering 2(2), 179–208.
3. EN 1993-1-3. *Eurocode 3 – Design of steel structures – Part 1-3: Cold-formed members and sheeting* (Sec. 3.2.2).

*Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation.*
