# Case 23 – Subsea pipe under outside water pressure: collapse vs. 11 published tests and DNV-OS-F101

**Status (16 Dec 2026): complete – laptop runs L23 (TEST, run 1, run 2 = L23b, L23c).**

**In one sentence:** I squeezed 11 test pipes and 11 pipeline-type pipes from the outside in Abaqus until they collapsed
and compared the collapse pressure with the published tests and with the DNV system-collapse formula. Abaqus is on
average **4 % below the tests** (0.84–1.02 × test), and for an X65-type pipe it is **3–4 % above DNV for D/t 25–45**
and **14 % above DNV for the thick pipe (D/t 15)**.

![Abaqus and DNV against the 11 tests](figures/chart_L23_tests.png)

---

## 1. Why this problem

A pipeline on the seabed carries the outside water pressure all its life. During laying and before it is filled, the
pipe is empty, so the full water pressure tries to flatten it. A round pipe with a small out-of-roundness (ovality)
becomes more and more oval until it suddenly collapses. DNV-OS-F101 (now DNV-ST-F101) checks this with one equation,
the "system collapse" check. This case checks that equation with a nonlinear FE model, after first checking the FE
model against real collapse tests.

## 2. What is compared

1. **Published tests:** the 11 collapse tests of Xu et al. (2022): 9 small stainless steel pipes (SS304, R1–R9) and
   2 full-scale steel pipes (Q345, F1–F2), D/t 24–82. Diameter, wall, ovality, length, material curve and test collapse
   pressure are from the paper's Tables 1–2; the stress–strain law is the paper's Ramberg-Osgood law (eq 6).
2. **DNV system collapse:** DNV-OS-F101 (2012) Sec. 5 D400, eq 5.11–5.14:
   $(p_c - p_{el})(p_c^2 - p_p^2) = p_c\,p_{el}\,p_p\,f_0\,D/t$, with $p_{el} = 2E(t/D)^3/(1-\nu^2)$,
   $p_p = f_y\,\alpha_{fab}\,2t/D$ and $f_0$ not taken below 0.5 %. The equations were read from the page images of the
   standard, not typed from memory. As a check of my code, it gives the DNV column of Xu et al. Table 3 within 1–2 %
   for all 11 pipes. For the test pipes DNV uses $f_y = \sigma_{0.2}$ and $\alpha_{fab} = 1$.
3. **An X65-type pipeline pipe (my picks):** D = 323.9 mm, $f_y$ = 450 MPa, E = 207 GPa, elastic–perfectly plastic (the
   DNV assumption), $\alpha_{fab}$ = 1. Two sweeps: D/t = 15, 20, 25, 30, 35, 40, 45 at $f_0$ = 0.5 %, and
   $f_0$ = 0.25, 0.5, 1.0, 1.5, 2.0 % at D/t = 25.
4. One test pipe (R2) without the end-cap force, to see what the closed-end axial compression does.

## 3. The model (Abaqus/Standard, `pipe_collapse.py` writes the .inp files; no Abaqus/CAE)

- **Mesh:** a quarter of the cross-section and half of the length (three symmetry planes); C3D8I solids,
  4 through the wall × 32 around the quarter × 8 per diameter along. A regular grid, written node by node.
- **Ovality:** every node is moved radially by $w = (f_0 D/4)\cos 2\theta$, so $(D_{max} - D_{min})/D = f_0$, uniform
  along the pipe.
- **Length:** test pipes: the real test length (12–22 D); pipeline pipes: 20 D.
- **Ends:** held round and kept plane (one *EQUATION per node to one end point), as with welded end flanges. The end-cap
  force $p\,\pi D^2/4$ acts on that point as axial compression (closed ends).
- **Load:** outside pressure on the outer faces (*DLOAD, face P4).
- **Steps:** LBA (*BUCKLE, 1 MPa), then Riks (large displacements, plasticity) with the reference pressure equal to the
  DNV value. The collapse pressure is the highest pressure reached. Riks stops when the top of the pipe has moved in by
  0.05 D.

## 4. Built-in checks (lessons from earlier cases)

Every run writes these checks into its log; all 23 final runs passed all three:

| Check | What is asked | Result |
|---|---|---|
| Pressure direction | In the first Riks increment the minor-axis point and the 45° point must move **inwards** | Inward in all runs |
| LBA eigenvalue | Must be positive, with $p_1/p_{el}$ ≈ 1.1–1.2 ($p_{el}$ uses the outer diameter, the ring bends about the mean diameter) | Positive; 1.08–1.22 |
| Peak | The pressure must drop by at least 2 % after the highest value | Clear peak in all runs |

## 5. Results

### 5.1 Against the 11 tests (real test lengths)

| Pipe | D (mm) | t (mm) | D/t | f0 (%) | Length / D | Test (MPa) | Abaqus (MPa) | Abaqus / test | DNV / test | Xu FE / test |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| R1 | 50.1 | 2.10 | 23.9 | 0.86 | 20 | 14.39 | 13.63 | 0.947 | 0.989 | 1.027 |
| R3 | 102.3 | 2.96 | 34.6 | 0.46 | 20 | 7.64 | 7.08 | 0.927 | 1.052 | 1.046 |
| R2 | 102.0 | 2.91 | 35.0 | 0.22 | 20 | 8.55 | 7.52 | 0.879 | 0.912 | 1.012 |
| F2 | 356.3 | 9.81 | 36.3 | 0.34 | 20 | 8.67 | 8.42 | 0.971 | 0.973 | 1.021 |
| R4 | 108.2 | 2.93 | 36.9 | 0.43 | 18 | 6.64 | 6.17 | 0.929 | 1.033 | 1.041 |
| R5 | 89.3 | 2.00 | 44.7 | 0.47 | 18 | 3.76 | 3.82 | 1.017 | 1.104 | 1.090 |
| F1 | 325.2 | 7.08 | 45.9 | 0.53 | 22 | 4.20 | 4.18 | 0.996 | 1.022 | 1.038 |
| R6 | 168.4 | 2.96 | 56.8 | 0.61 | 12 | 2.03 | 2.06 | 1.017 | 1.016 | 1.010 |
| R7 | 133.2 | 2.00 | 66.7 | 0.80 | 15 | 1.21 | 1.23 | 1.015 | 1.048 | 1.033 |
| R8 | 140.6 | 1.96 | 71.6 | 0.46 | 14 | 1.10 | 1.10 | 1.002 | 0.976 | 0.991 |
| R9 | 158.7 | 1.94 | 81.9 | 2.43 | 13 | 0.71 | 0.59 | 0.835 | 0.830 | 0.986 |
| **Mean** | | | | | | | | **0.958** | **0.996** | **1.027** |

- For the **thin pipes (D/t 45–72)** Abaqus is within 2 % of every test.
- For the **thicker pipes (D/t 24–37)** Abaqus is 3–12 % **below** the tests (on the safe side). These pipes collapse
  after the steel has started to yield, so the result depends on the shape of the stress–strain curve; my model uses
  one Ramberg-Osgood curve per material from the paper, not the curve of each pipe.
- **R9** (2.4 % ovality, much larger than the others) is 16–17 % below the test in both Abaqus and DNV. The likely
  reason: the paper gives the largest measured ovality, and I apply it along the whole pipe, which is harsher than
  a local oval spot. Xu et al. match R9 in their FE, so their imperfection model must differ from mine.
- Xu et al.'s own FE is on average 3 % above the tests; mine is 4 % below. Both are within about ±10 % except R9.

![Load paths of the 11 test pipes](figures/chart_L23_load_paths.png)

*Pressure / test collapse pressure against the inward movement of the top of the pipe. Every pipe has a clear peak and
then loses load quickly, the typical collapse of a pipe under outside pressure.*

### 5.2 X65-type pipe against DNV-OS-F101 (20 D long)

| Run | D/t | f0 (%) | LBA p1 / pel | pp (MPa) | DNV pc (MPa) | Abaqus pc (MPa) | Abaqus / DNV | Abaqus / pp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| EPP_Dt15_f050 | 15 | 0.50 | 1.219 | 60.0 | 56.26 | 63.86 | 1.135 | 1.064 |
| EPP_Dt20_f050 | 20 | 0.50 | 1.164 | 45.0 | 38.55 | 40.83 | 1.059 | 0.907 |
| EPP_Dt25_f050 | 25 | 0.50 | 1.132 | 36.0 | 24.50 | 25.24 | 1.030 | 0.701 |
| EPP_Dt30_f050 | 30 | 0.50 | 1.111 | 30.0 | 15.14 | 15.64 | 1.033 | 0.521 |
| EPP_Dt35_f050 | 35 | 0.50 | 1.097 | 25.7 | 9.78 | 10.17 | 1.039 | 0.395 |
| EPP_Dt40_f050 | 40 | 0.50 | 1.087 | 22.5 | 6.65 | 6.92 | 1.041 | 0.308 |
| EPP_Dt45_f050 | 45 | 0.50 | 1.080 | 20.0 | 4.71 | 4.91 | 1.042 | 0.246 |
| EPP_Dt25_f025 | 25 | 0.25 | 1.132 | 36.0 | 24.50 | 27.66 | 1.129 | 0.768 |
| EPP_Dt25_f100 | 25 | 1.00 | 1.132 | 36.0 | 22.01 | 22.16 | 1.007 | 0.616 |
| EPP_Dt25_f150 | 25 | 1.50 | 1.132 | 36.0 | 20.19 | 20.14 | 0.998 | 0.559 |
| EPP_Dt25_f200 | 25 | 2.00 | 1.132 | 36.0 | 18.73 | 18.62 | 0.994 | 0.517 |

![DNV sweep](figures/chart_L23_dnv_sweep.png)

- **D/t 25–45:** Abaqus is 3–4 % above DNV. The DNV equation fits the FE well for normal pipeline walls.
- **Thick pipes:** Abaqus is 6 % above DNV at D/t 20 and 14 % at D/t 15. At D/t 15 Abaqus even goes **above** the
  plastic pressure $p_p$ (1.064 × $p_p$). This is physical, not an error: with closed ends the wall is pressed both
  around (hoop) and along (end cap, about half the hoop stress). Under this two-way compression, von Mises yielding
  starts at about $2/\sqrt{3} \approx 1.155$ × the one-way value, and $p_p$ is based on one-way (hoop) yield only.
- **Ovality:** for $f_0$ = 1–2 % Abaqus and DNV agree within 1 %. For $f_0$ = 0.25 % Abaqus is 13 % above DNV because
  DNV does not let $f_0$ go below 0.5 % (eq 5.14). The chart also shows the DNV curve without that floor (dashed): it
  follows the FE trend. The floor is a deliberate safety margin in the standard.

### 5.3 How the pipe collapses (same scale for all pipes)

![Ring shapes of four test pipes](figures/chart_L23_ring_compare.png)

*Cross-section in the middle of the pipe, quarter model mirrored to the full ring. Top row: near the peak, displacement
× 5. Bottom row: end of the run, true scale. All four pipes flatten in the same two-lobe (oval) shape: the minor axis
moves in and the major axis moves out.*

### 5.4 End-cap force

R2 without the end-cap force collapses at 7.16 MPa, against 7.52 MPa with it, i.e. **5 % lower without it.** The
axial compression from the closed ends delays hoop yielding (the same two-way effect as in 5.2), so here the end
cap helps. The DNV equation has no axial force term.

## 6. What went wrong on the way

- **TEST (R2):** Riks used all 200 small increments after the peak (405 s). The stop rule was changed to "top of the
  pipe moved in by 0.02 D" (later 0.05 D) and the largest arc step was raised.
- **Run 1 – all models 10 D long:** the thin pipes came out too strong (Abaqus / test 1.09–1.19 for R5–R8; LBA
  $p_1/p_{el}$ up to 1.41) and R9 stopped before its peak. The cause: the ends are held round and plane, and on a short
  model they stiffen the whole pipe. A CalculiX buckling check on R9 showed +36 % at 10 D but only +3.5 % at 20 D; for
  the thick R2 it was +9 % against +3 %. **Run 2** used the real test lengths and 20 D for the pipeline pipes.
- **Run 2:** four pipeline runs (D/t 20 and 25, $f_0$ 1.5 and 2 %) took too large arc steps across the peak (D/t 20
  gave 0.98 × DNV, out of trend). **L23c** re-ran those four with the largest arc step cut from 0.5 to 0.1:
  D/t 20 became 1.059 × DNV, in line with its neighbours. The final table uses the L23c values for these four.
- **CalculiX pre-check:** CalculiX's buckling step treats pressure as a dead load (the n = 2 mode came out 4/3 × the
  follower value) and its C3D8I element gave false buckling modes. CalculiX was therefore used only for the linear
  direction check, the length effect (C3D20R) and an approximate nonlinear collapse of R2 (7.80 MPa, Abaqus 7.81 in the
  10 D TEST). Files in `calculix_check/`.

## 7. Limits

- Uniform ovality along the whole pipe; no local dents, no wall-thickness variation, no residual stresses from pipe
  making (DNV's $\alpha_{fab}$ = 1 here; UOE pipes would use 0.85).
- One stress–strain curve per material (from the paper), not one per pipe.
- Outside pressure only: no bending or tension (DNV's combined loading check is not covered).
- Quarter / half model: only symmetric (oval, two-lobe) collapse shapes are possible, which is the shape seen in the
  tests and in the LBA.

## 8. Files

| File | What it is |
|---|---|
| `pipe_collapse.py` | Writes and runs all Abaqus input files (`abaqus python pipe_collapse.py`), reads the .odb, writes the logs and tables; includes `dnv_pc()` (DNV eq 5.11–5.14) |
| `run_L23_TEST.bat`, `run_L23.bat`, `run_L23b.bat`, `run_L23c.bat` | TEST (R2), run 1 (10 D), run 2 (test lengths / 20 D), L23c (finer arc steps for four runs) |
| `make_L23_charts.py` | All charts of this README from `results_final/` |
| `results_final/L23_results_final.csv` | Final result table (run 2, with the four L23c rows; column `source`) |
| `results_final/<job>_curve.csv`, `<job>_ring.csv` | Load path and ring displacements of every run |
| `calculix_check/` | CalculiX pre-checks (direction, LBA, length effect, nonlinear R2) with their own README |
| `figures/` | Charts |

## 9. What AI did and what I did

The input generator, the DNV function, the run scripts, the CalculiX checks and the charts were written with an AI
assistant (Claude). I chose the benchmark and the checks, ran every analysis on my laptop and checked every number and
picture.

## 10. References

1. Xu et al. (2022), *China Ocean Engineering*, 36(4), 565–574, doi:10.1007/s13344-022-0049-0 – collapse tests of
   11 steel pipes under outside pressure (Tables 1–3 used here).
2. DNV-OS-F101 *Submarine Pipeline Systems*, Oct 2010 (amended Aug 2012), Sec. 5 D400 (system collapse), eq 5.11–5.14.
   The current DNV-ST-F101 (2021) keeps the same system-collapse equation.

*Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation.*
