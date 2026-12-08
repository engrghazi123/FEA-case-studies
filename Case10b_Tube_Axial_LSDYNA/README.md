# Case 10b – The Case 10 axial tubes again, in LS-DYNA: does a second solver give the same buckling strength?

**Status (7 Dec 2026): done.** 15 runs on the server (S11), post-processing and charts on the laptop.

**In one sentence:** I ran the 15 axially compressed 10 m tubes of [Case 10](../Case10_Monopile_Dt/) (Abaqus, static
Riks method) again in LS-DYNA (explicit, pushed slowly). The peak force of the two solvers agrees **within −0.1 % to
+1.1 %** for every tube, so the Case 10 comparison with EN 1993-1-6 does not depend on the solver.

![Peak force against D/t, LS-DYNA and Abaqus](figures/chart_S11_peak_vs_dt.png)

---

## 1. Why this problem

Case 10 found that, in axial compression, a tube with a class C weld depression reaches almost exactly the
EN 1993-1-6:2007 value (Abaqus / code = 1.00 at D/t 80). A result so close to a code line is worth checking with a
**second, independent solver**: different element, different way of solving (explicit dynamics instead of a static
path-following method), different program.

## 2. The model (LS-DYNA R16.2, explicit, written by a Python script)

The same 15 tubes as Case 10, section 8:

- **Tube:** D = 10 m, L = 2 D = 20 m, D/t 80 / 120 / 160 / 200 / 240 (t = 125 … 41.7 mm).
- **Steel:** S355, elastic – perfectly plastic, $f_y$ by thickness (EN 10025-2: 295, 315, 335 MPa), no strain rate.
- **Mesh:** the same rule as Case 10, $0.172\sqrt{Rt}$ along and $0.344\sqrt{Rt}$ around (17 168 to 52 224 shells).
- **Shells:** ELFORM 16 (fully integrated), 5 points through the thickness (Abaqus: S4R).
- **Imperfection:** none (perfect), or one ring-shaped weld depression at mid-length with the Rotter–Teng shape,
  sized with the EN 1993-1-6 gauge rule, the **same depth** as Case 10 (`calibrate_dent.py` copied from Case 10):

| D/t | 80 | 120 | 160 | 200 | 240 |
|---|---:|---:|---:|---:|---:|
| class A depth $d_0$ (mm) | 18.5 | 15.1 | 13.1 | 11.7 | 10.7 |
| class C depth $d_0$ (mm) | 49.5 | 40.4 | 35.0 | 31.3 | 28.6 |

- **Ends:** bottom ring fully fixed; top ring held in x, z and all rotations and pushed down along the axis: a smooth
  start over 0.1 s, then a constant 127 mm/s, 70 mm in 0.6 s.
- **Result:** force = reaction at the bottom ring, divided by the squash load $N_{pl} = 2\pi R t f_y$; shortening =
  movement of the top ring.

Pushing at 127 mm/s is slow for a 20 m steel tube: the kinetic energy at the peak is **0.01–0.02 %** of the internal
energy, so the runs behave like a static test.

## 3. Results

Peak axial force / squash load:

| D/t | Perfect: LS-DYNA / Abaqus | Class A: LS-DYNA / Abaqus | Class C: LS-DYNA / Abaqus | Difference (perfect, A, C) |
|---|---|---|---|---|
| 80 | 0.9980 / 0.9987 | 0.9756 / 0.9757 | 0.9208 / 0.9208 | −0.07 %, −0.01 %, 0.00 % |
| 120 | 0.9946 / 0.9952 | 0.9621 / 0.9624 | 0.8803 / 0.8794 | −0.06 %, −0.04 %, +0.10 % |
| 160 | 0.9900 / 0.9901 | 0.9466 / 0.9438 | 0.8373 / 0.8366 | −0.01 %, +0.30 %, +0.08 % |
| 200 | 0.9856 / 0.9842 | 0.9313 / 0.9266 | 0.8001 / 0.7973 | +0.14 %, +0.51 %, +0.36 % |
| 240 | 0.9806 / 0.9787 | 0.9136 / 0.9034 | 0.7628 / 0.7578 | +0.20 %, +1.13 %, +0.66 % |

The shortening at the peak agrees too: 26.5–32.3 mm in LS-DYNA against 26.0–32.5 mm in Abaqus.

**Against the code (LS-DYNA peak / EN 1993-1-6:2007):**

| D/t | 80 | 120 | 160 | 200 | 240 |
|---|---:|---:|---:|---:|---:|
| class A | 1.04 | 1.09 | 1.14 | 1.17 | 1.21 |
| class C | **1.00** | 1.03 | 1.07 | 1.10 | 1.14 |

These are the Case 10 numbers within 0.01 (Abaqus: class C 1.00 → 1.13, class A 1.04 → 1.19).

![Force against shortening](figures/chart_S11_curves.png)

## 4. What this means

1. **The two solvers agree on the peak.** The largest difference is 1.1 % (class A, D/t 240); 11 of the 15 tubes are
   within 0.3 %. The differences grow a little with D/t, where the thinner wall is more sensitive to how the element
   is built (ELFORM 16 here, S4R in Abaqus).
2. **The Case 10 finding stands:** in axial compression a tube with a class C weld depression has almost no strength
   left above the EN 1993-1-6:2007 value at D/t 80 (1.00), and 3–14 % for thinner walls.
3. **After the peak the perfect tubes differ, and that is expected.** In Abaqus the perfect tube follows a smooth,
   ring-symmetric path down. In LS-DYNA the perfect tubes of D/t 160 and 240 **suddenly collapse** at 35–37 mm of
   shortening and then follow the class C curve. A perfectly round tube has no reason to choose a buckle shape; the
   static method can stay on the symmetric path, while the explicit run picks a wrinkle shape from tiny rounding
   errors. A real tube is never perfect, so the LS-DYNA drop is the more realistic picture. The peak force, which is
   what the code checks, is the same in both.
4. For D/t 80 the force after the peak (beyond about 40 mm) is 5–10 % lower in LS-DYNA than in Abaqus. The peak is not
   affected; I did not study this part further.

**What the tubes look like at the end of the push (70 mm)** (LS-DYNA; colour = plastic strain, largest value through
the thickness, 0 to 0.05):

![D/t 160 at the end](figures/pic_S11_DT160_end.png)
![D/t 240 at the end](figures/pic_S11_DT240_end.png)
*Top: D/t 160. Bottom: D/t 240. Perfect tube, class A dent, class C dent. The perfect tubes buckle in a ring next to
an end ring (at the top for D/t 160, at the bottom for D/t 240); the tubes with a weld dent buckle at the dent, at
mid-length.*

## 5. Checks

| Check | Result |
|---|---|
| All 15 runs | normal termination (2–5 min each on 12 cores) |
| Kinetic / internal energy at the peak | 0.01–0.02 % (static behaviour) |
| Kinetic / internal energy during the collapse of the perfect tubes | at most 1.4 % (D/t 240) |
| Energy ratio | 1.000–1.006 |
| Hourglass energy | 0 (ELFORM 16) |
| Same dent depth and N_pl as Case 10 | taken from the same formulas; the depths are listed in `S11_jobs.csv` |
| LS-DYNA cards | every number at most 10 characters (checked by `check_cards()` before the files went to the server) |

## 6. Limits

- The same limits as Case 10, section 8: a static push on a short tube (2 D) with rigid ends, no residual stresses,
  no pile-driving impact, no soil, one dent shape.
- The Abaqus numbers are taken from the Case 10 result tables (copied into `abaqus_case10/`); the Abaqus runs were not
  repeated.

## 7. Files

| File | What it does |
|---|---|
| `tube_axial_k.py` | writes the 15 input files (uses `calibrate_dent.py` from Case 10) and `S11_jobs.csv` |
| `run_S11_A.bat`, `run_S11_B.bat`, `run_S11_ALL.bat`, `run_one.bat`, `find_lsdyna.bat` | run the jobs on Windows (12 cores per job) |
| `collect_S11_results.bat`, `collect_S11_d3plot.bat` | copy only the result files from the server |
| `abaqus_case10/` | the Case 10 Abaqus results (axial peak table, code summary and force–shortening curves) |
| `post/post_S11.py` | reads the `binout` files; writes `results_S11/S11_results.csv` and one curve per run |
| `post/make_S11_charts.py` | draws the two charts in `figures/` |
| `post/make_S11_pictures.py`, `post/dyna_pics.py` | pictures straight from the `d3plot` files (lasso-python + pyvista, no LS-PrePost); colour = plastic strain |

```
python post/post_S11.py
python post/make_S11_charts.py
```

Large files (`d3plot`, `binout`) are not stored in this repository.

## 8. What AI did and what I did

The input generator, the run scripts, the post-processing and the charts were written with an AI assistant (Claude).
I chose the checks, ran every analysis on the servers and compared every number.

## 9. References

1. EN 1993-1-6:2007, *Eurocode 3 – Design of steel structures – Part 1-6: Strength and stability of shell structures*
   (buckling strength, weld depression classes, gauge rule).
2. J.M. Rotter, J.G. Teng (1989). Elastic stability of cylindrical shells with weld depressions. *Journal of Structural
   Engineering* (ASCE) 115(5), 1244–1263, doi 10.1061/(ASCE)0733-9445(1989)115:5(1244).
3. A.J. Sadowski, M. Seidel (2023). 8-MW wind turbine tower computational shell buckling benchmark. Part 2: Detailed
   reference solution. *Engineering Failure Analysis* 148, 107133 (mesh rule and dent calibration).
4. EN 10025-2, *Hot rolled products of structural steels – Part 2* (yield stress by thickness).
5. Case 10 of this repository (the Abaqus model and results).

The standards are only cited; no text or figures from them are reproduced here.

*Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation.*
