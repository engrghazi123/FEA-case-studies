# Case 10 – Monopile tubes, D/t 80–240: bending and axial buckling strength with weld dents (EN 1993-1-6)

**Question (from a LinkedIn comment on the tower post).** The comment said that design codes cover D/t up to about 120,
practice uses about 130–150 for monopiles, and the IEA 15 MW reference monopile goes to about 180–240. How does the bending strength
of a steel tube change when the wall gets thinner, and how much does a weld dent cost at each D/t? Section 8 adds
axial compression, the load that a pile sees during driving.

**Short answer.**

- The peak moment falls from 0.96 M_pl (D/t 80) to 0.82 M_pl (D/t 240) for a perfect tube.
- A weld dent of the size allowed by EN 1993-1-6 class C costs 8 % at D/t 80 and 27 % at D/t 240.
  So the thinner the wall, the more the build quality matters.
- The EN 1993-1-6:2007 design value is 15–26 % below the Abaqus peak at every D/t.
  Most of that margin comes from the way the 2007 code defines the moment (first yield, see section 5).
- **Follow-up (section 7):** for a tube twice as long, the class C margin over the code falls to 7–16 %, and a finer
  mesh changes the peaks by −1 % to +3 % (only 0.2–0.3 % at D/t 160). The main trend (thinner wall → a class C dent
  costs more) stays.
- **Axial compression (section 8):** here the EN 1993-1-6:2007 value is close to the Abaqus peak. With a class C dent
  the Abaqus peak equals the code at D/t 80 (−0.2 %) and is 3–13 % above it for D/t 120–240, against 7–21 % in
  bending. The class C dent costs 8 % (D/t 80) to 23 % (D/t 240) of the axial strength.

![chart](figures/chart_dt_strength.png)

![axial chart](figures/chart_dt_axial.png)

## 1. Model

| Item | Value |
|---|---|
| Tube | mid-surface radius R = 5000 mm (D = 10 m), length L = 20 m (2 D) |
| Wall | t = 2R/(D/t): 125, 83.3, 62.5, 50, 41.7 mm for D/t = 80, 120, 160, 200, 240 |
| Steel | S355, elastic – perfectly plastic, E = 210 GPa, ν = 0.3; f_y by plate thickness (EN 10025-2): 295 / 315 / 335 / 335 / 335 MPa |
| Elements | S4R shells; element size 0.172 √(Rt) along the tube and 0.344 √(Rt) around it (the mesh rule of the 8-MW benchmark, Case 02); 17 168 to 52 224 elements |
| Ends | both ends rigid (kinematic coupling to a centre point); bottom fixed; pure bending moment at the top |
| Solver | Riks (arc length), large displacements; the run is stopped after the peak |
| Imperfection | one axisymmetric weld depression at mid-length (Rotter & Teng 1989 shape) |

The dent depth comes from the EN 1993-1-6 tolerance rule, the same rule as in Case 03 step 6. A straight gauge of length
$l_{gx} = 4\sqrt{Rt}$ may measure a depth of at most $U_0\, l_{gx}$, with $U_0 = 0.006$ (class A) or $0.016$ (class C).
The script scales the Rotter–Teng shape until the gauge reads exactly this depth.
Dent depth $d_0$: class A 18.5 → 10.7 mm, class C 49.5 → 28.6 mm (D/t 80 → 240).

**Load factor.** $M/M_{pl}$ with the plastic moment of a thin tube, $M_{pl} = 4R^2 t f_y$.

## 2. Check 1: linear buckling (LBA) against classical theory

Before the nonlinear runs I checked the model with a linear buckling analysis (6 modes, Lanczos).
The classical buckling stress of a cylinder is $\sigma_{cl} = 0.605\,E\,t/R$, and the moment that brings the extreme
fibre to this stress is $M_{cl} = \sigma_{cl}\,\pi R^2 t$.

| D/t | $M_{cr}/M_{pl}$ (FE) | $M_{cr}/M_{cl}$ | slenderness $\sqrt{M_{pl}/M_{cr}}$ |
|---|---|---|---|
| 80 | 8.689 | 1.028 | 0.339 |
| 120 | 5.398 | 1.022 | 0.430 |
| 160 | 3.797 | 1.020 | 0.513 |
| 200 | 3.031 | 1.017 | 0.574 |
| 240 | 2.521 | 1.016 | 0.630 |

The FE buckling moment is 1.6–2.8 % above classical theory. This is expected: in bending only a narrow strip on the
compression side is at the peak stress, so bending buckles a little later than uniform compression.
All tubes have a low slenderness (below 0.65), so plasticity and buckling act together. This is why the
nonlinear analysis (GMNIA) is needed.

## 3. Check 2: the code value (EN 1993-1-6:2007, Annex D)

Meridional (along-the-tube) buckling, $C_x = 1$, quality class A ($Q = 40$) or C ($Q = 16$):

$$\sigma_{x,Rcr} = 0.605\,E\,\frac{t}{R}, \qquad \Delta w_k = \frac{1}{Q}\sqrt{\frac{R}{t}}\;t, \qquad
\alpha_x = \frac{0.62}{1 + 1.91\,(\Delta w_k/t)^{1.44}}$$

$$\bar\lambda_x = \sqrt{\frac{f_y}{\sigma_{x,Rcr}}}, \quad \bar\lambda_0 = 0.2,\quad \beta = 0.6,\quad \eta = 1,\quad
\bar\lambda_p = \sqrt{\frac{\alpha_x}{1-\beta}}$$

$$\chi = 1 - \beta\,\frac{\bar\lambda_x - \bar\lambda_0}{\bar\lambda_p - \bar\lambda_0}\quad(\bar\lambda_0 < \bar\lambda_x < \bar\lambda_p)$$

$$M_{Rk} = \chi\,f_y\,\pi R^2 t \qquad\Rightarrow\qquad \frac{M_{Rk}}{M_{pl}} = \chi\,\frac{\pi}{4} = 0.785\,\chi$$

The 2007 rules treat bending like uniform compression and check the stress at the extreme fibre. So even with
$\chi = 1$ the code moment can never be more than $\pi R^2 t f_y$, the first-yield moment, which is 21 % below $M_{pl}$.

Example, D/t = 160, class C: $t = 62.5$ mm, $f_y = 335$ MPa, $\sigma_{x,Rcr} = 1588.1$ MPa,
$\bar\lambda_x = 0.459$, $\alpha_x = 0.339$, $\chi = 0.784$, so $M_{Rk}/M_{pl} = 0.785 \times 0.784 = 0.616$.

The chart script recomputes every code value with its own copy of these formulas and stops if they differ from the
run file.

## 4. Results

Peak moment $M_{max}/M_{pl}$ from Abaqus, and the EN 2007 value:

| D/t | t (mm) | perfect | class A | class C | EN A | EN C | dent cost A | dent cost C | FE / EN, A | FE / EN, C |
|---|---|---|---|---|---|---|---|---|---|---|
| 80 | 125.0 | 0.960 | 0.928 | 0.879 | 0.735 | 0.725 | 3.3 % | 8.4 % | 1.26 | 1.21 |
| 120 | 83.3 | 0.917 | 0.868 | 0.794 | 0.693 | 0.671 | 5.3 % | 13.5 % | 1.25 | 1.18 |
| 160 | 62.5 | 0.875 | 0.807 | 0.715 | 0.654 | 0.616 | 7.8 % | 18.3 % | 1.23 | 1.16 |
| 200 | 50.0 | 0.826 | 0.769 | 0.654 | 0.623 | 0.570 | 6.9 % | 20.8 % | 1.24 | 1.15 |
| 240 | 41.7 | 0.820 | 0.714 | 0.602 | 0.594 | 0.526 | 13.0 % | 26.6 % | 1.20 | 1.15 |

"Dent cost" = $1 - M_{dent}/M_{perfect}$. All 15 runs passed their peak clearly (the moment drops after it), so every
value is a true maximum. All numbers are in `results_dt/dt_summary.csv`.

## 5. What this means

1. **Thinner wall, lower strength.** Going from D/t 80 to 240 removes 15 % of the strength of a perfect tube and
   32 % of the strength of a class C tube (0.879 → 0.602).
2. **Build quality matters more for thin walls.** The class C dent costs 8 % at D/t 80 but 27 % at D/t 240.
   The class A dent costs 3 % → 13 %. At D/t 240, a class C tube is 16 % weaker than a class A tube.
3. **The 2007 code is safe here, with a margin of 15–26 %.** But look at where the margin comes from. If I take
   the code's $\chi$ and apply it to the plastic moment ($\chi\,M_{pl}$) instead of the first-yield moment, the FE peak
   is **below** that value: class A by 1–6 %, class C by 5–10 % (column `FE_over_chiMpl` in the summary file).
   So the margin is mostly the factor $\pi/4$ in the definition, not a spare buckling margin. Simply "using
   $M_{pl}$ with the 2007 $\chi$" would not be safe.
4. The margin also shrinks slowly with D/t (class A: 1.26 → 1.20), so the code is a little less conservative for the
   thinnest walls in this study.

## 6. Honest limits

- **One dent shape, one position.** The dent is one axisymmetric weld depression at mid-length. Real tubes have many
  welds and other imperfection shapes. The Rotter–Teng shape was derived for thinner shells (R/t > 100, i.e. D/t > 200);
  here I use it as an assumed shape at all D/t.
- **No residual stresses**, no soil, no ovalisation from fabrication, and no combined load (bending and axial
  compression are studied separately, section 8).
- **Short tube with rigid ends** (L = 2D). Checked in section 7: a tube twice as long is up to 8 % weaker.
- **Mesh.** The mesh follows the rule that matched the 8-MW benchmark in Case 02. Checked in section 7: a 1.5 × finer
  mesh changes the peak by 0.2–0.3 % at D/t 160 and by −1.2 % (perfect) / +3.2 % (class A) at D/t 240.
- **The perfect tube at D/t 240** (0.820) is almost the same as at D/t 200 (0.826). The pictures below (made on 8 Dec
  from the result files) show why: at D/t 240 the perfect tube does **not** buckle in the middle. Its wrinkles form
  **at the two ends**, about 0.7 m from the rigid end plates (largest plastic strain at 19.3 m of the 20 m tube). The
  rigid ends stop the tube from going oval there, and this disturbance is enough to start the wrinkle in the thin
  D/t 240 wall. At D/t 200 (and 160) the wrinkle forms in the middle (10.0 m and 11.3 m), as it should.
  So the **perfect D/t 240 value is set by the end condition of the model**, not by the tube, and it should be read as
  a lower bound of the perfect-tube strength. The **dented tubes are not affected**: with a class C dent the wrinkle
  forms at the dent in the middle (10.0 m) at D/t 200 and 240. These are the design-relevant results.

| Perfect tube, D/t 200 | Perfect tube, D/t 240 | Class C dent, D/t 240 |
|---|---|---|
| ![D/t 200 perfect](figures/pic_C10_DT200_perfect_after_peak.png) | ![D/t 240 perfect](figures/pic_C10_DT240_perfect_after_peak.png) | ![D/t 240 class C](figures/pic_C10_DT240_classC_after_peak.png) |
| wrinkle in the middle | wrinkles at both rigid ends | wrinkle at the dent (middle) |

  *Plastic strain (PEEQ, 0–0.02) on the compressed side, saved step just after the peak (increment 30 for the perfect
  tubes, 20 for class C), deformation × 5. Made with `make_pictures_buckles.py` (Abaqus/CAE without the window).*
- **Only the 2007 code.** The second-generation EN 1993-1-6 has separate rules for bending. I did not check them in
  this case; that is a good next step.
- After the peak, Riks can follow the curve backwards (snap-back), which is the hook at the end of the dented curves in
  the lower chart. Only the peak is used.

## 7. Follow-up (2 Dec): longer tube and finer mesh

Two limits of sections 1–6 were tested with 19 more Abaqus runs (same model, same dent rule; server, 2 cores each,
2 Dec 16:58–20:21): all 15 tubes again with twice the length, and a 1.5 × finer mesh at D/t 160 and 240.

**A. Tube twice as long (L = 4D = 40 m)** (`results_dt_long/`)

| D/t | perfect, L = 4D (L = 2D) | class A, L = 4D (L = 2D) | class C, L = 4D (L = 2D) | FE / EN 2007, class A | FE / EN 2007, class C |
|---|---|---|---|---|---|
| 80 | 0.956 (0.960) | 0.896 (0.928) | 0.840 (0.879) | 1.22 (1.26) | 1.16 (1.21) |
| 120 | 0.871 \* (0.917) | 0.823 (0.868) | 0.757 (0.794) | 1.19 (1.25) | 1.13 (1.18) |
| 160 | 0.845 \* (0.875) | 0.783 (0.807) | 0.662 (0.715) | 1.20 (1.23) | 1.07 (1.16) |
| 200 | 0.810 (0.826) | 0.751 (0.769) | 0.633 (0.654) | 1.21 (1.24) | 1.11 (1.15) |
| 240 | ≈ 0.79 \* (0.820) | 0.724 (0.714) | 0.577 (0.602) | 1.22 (1.20) | 1.10 (1.15) |

Values: $M_{max}/M_{pl}$; in brackets the same tube with L = 2D (section 4). All numbers in
`results_dt_long/dt_results.csv`; comparison table `dt_long_vs_short.csv`.

\* In the first runs these three perfect tubes did not show a drop after the peak: the arc-length steps became tiny and
the run stopped moving (lower limits 0.847, 0.812 and 0.796). They were run again on 2 Dec (S8, jobs `..._L4_R`) with
2 × smaller arc-length steps and up to 600 increments. D/t 120 and 160 now pass a clear peak, **0.871** and **0.845**
(the moment fell 23 % after it). At D/t 240 the run stopped moving again, at 0.7924 (first run 0.7963), so the
perfect long tube at D/t 240 is "about 0.79–0.80". Every dented run passed its peak clearly (the moment fell 10–24 %
after it).

**B. Finer mesh (elements 1.5 × smaller in both directions), L = 2D** (`results_dt_mesh/`)

| Run | normal mesh | finer mesh | change |
|---|---|---|---|
| D/t 160, class A | 0.807 | 0.805 | −0.2 % |
| D/t 160, class C | 0.715 | 0.713 | −0.3 % |
| D/t 240, perfect | 0.820 | 0.810 | −1.2 % |
| D/t 240, class A | 0.714 | 0.736 | +3.2 % |

All four runs passed their peak (the moment fell 5–23 % after it).

**What the follow-up changes**

1. **The main message stays.** The class C dent costs (against the perfect tube of the same length) 8 → 13 → 18 → 21 →
   27 % for D/t 80 → 240 with L = 2D, and 12 → 13 → 22 → 22 → 27 % with L = 4D (D/t 240: against the perfect value
   0.792). Thinner walls are more sensitive to a class C dent.
2. **The longer tube is weaker:** by up to 8 % (0.4–7.5 %) for all perfect and dented tubes except one (D/t 240
   class A, +1.4 %, inside the mesh uncertainty). The short tube with rigid end rings holds the cross-section round.
3. **The margin over the 2007 code is smaller for the longer tube.** For class C the Abaqus peak is **7–16 %** above the
   EN 1993-1-6:2007 value with L = 4D (15–21 % with L = 2D); for class A 19–22 % (20–26 %). The code is still on the
   safe side at every D/t, but part of the margin in section 4 came from the short tube.
4. **Mesh.** At D/t 160, the D/t closest to today's practice, the finer mesh changes the peaks by only 0.2–0.3 %. Only
   the thinnest tube with a class A dent changes more (+3.2 %).
5. **Class A dents cost little and their numbers scatter:** 3–13 % depending on D/t, length and mesh, with no clear
   trend. Read them as "about 3–13 %"; the class C numbers are the robust ones.
6. **Perfect tubes at D/t 200–240** reach about 0.80–0.83 $M_{pl}$ with both lengths and both meshes. It is not a mesh
   effect. The pictures in section 6 (8 Dec) show that at D/t 240 the perfect short tube wrinkles next to the rigid
   ends, so this value is limited by the end condition; with a dent, the dent decides the strength.

## 8. Axial compression (S8, 2 Dec)

**Why.** In the LinkedIn discussion the critical case for monopiles was said to be pile driving, when the tube is pushed
along its length. So the same 15 tubes (L = 2D) were loaded in **axial compression** instead of bending: same mesh,
same dents, same steel. The top end is pushed down along the tube and the bottom end is fixed (`DT_LOAD=AXIAL` in
`dt_cylinder.py`, jobs `..._AX`, folder `results_dt_axial/`). 15 runs on the server, 2 cores each, 2 Dec 21:50–22:39.
A watcher stopped each run once the force had fallen 15 % below its peak, so every peak below is a clear maximum.

**Load factor.** $N/N_{pl}$ with the squash load $N_{pl} = 2\pi R t f_y$. The code value is simply
$N_{Rk}/N_{pl} = \chi$, with the same $\chi$ as in section 3 (uniform compression has no $\pi/4$ factor).

| D/t | perfect | class A | class C | EN A ($\chi$) | EN C ($\chi$) | dent cost A | dent cost C | FE / EN, A | FE / EN, C |
|---|---|---|---|---|---|---|---|---|---|
| 80 | 0.999 | 0.976 | 0.921 | 0.935 | 0.923 | 2.3 % | 7.8 % | 1.04 | **1.00** |
| 120 | 0.995 | 0.962 | 0.879 | 0.882 | 0.854 | 3.3 % | 11.6 % | 1.09 | 1.03 |
| 160 | 0.990 | 0.944 | 0.837 | 0.832 | 0.784 | 4.7 % | 15.5 % | 1.13 | 1.07 |
| 200 | 0.984 | 0.927 | 0.797 | 0.793 | 0.726 | 5.9 % | 19.0 % | 1.17 | 1.10 |
| 240 | 0.979 | 0.903 | 0.758 | 0.757 | 0.669 | 7.7 % | 22.6 % | 1.19 | 1.13 |

All numbers in `results_dt_axial/dt_axial_summary.csv` (written by `make_dt_axial_chart.py`, which recomputes every code
value and stops if it differs from the run file).

**What this means**

1. **In compression the code leaves little spare strength.** With a class C dent the Abaqus peak equals the code value
   at D/t 80 (0.921 against 0.923, −0.2 %, well inside the ±3 % mesh uncertainty of section 7). It is only 3 % above
   it at D/t 120 and 7 % at D/t 160. In bending the same dents are 7–21 % above the code (sections 4 and 7). The
   reason: the 2007 buckling rules were made for uniform compression, and in bending the code adds the first-yield
   ($\pi/4$) penalty of section 3.
2. **The dent costs more as the wall gets thinner**, as in bending: class C 8 → 23 %, class A 2 → 8 % (D/t 80 → 240).
3. **Perfect tubes reach almost the full squash load** (0.98–1.00). For these walls and S355 the perfect tube yields
   before it buckles, as expected from the low slenderness ($\bar\lambda_x$ = 0.30–0.56).
4. **The code is more cautious for thin walls:** at D/t 240 both dents are 13–19 % above the code, at D/t 80 only
   0–4 %. This is the same trend as in bending.

**Limits of section 8**

- A **static** push on a **short** tube (L = 2D) with rigid ends. There is no hammer impact, no stress wave, no soil
  around the pile and no global (column) buckling of a long pile, which may govern during driving. These results are
  about the **local** buckling strength of the wall only.
- One ring-shaped weld depression at mid-length. In axial compression this dent shape is the classic worst case,
  which may be one reason why the code and Abaqus agree so well here.
- The mesh check of section 7 was done in bending only; its ±3 % is assumed to hold here too.

**Second solver (7 Dec):** the same 15 axial tubes were run again in LS-DYNA in
[Case 10b](../Case10b_Tube_Axial_LSDYNA/): the peak force agrees with Abaqus within −0.1 % to +1.1 % for every tube.

## 9. Files

| File | What it does |
|---|---|
| `dt_cylinder.py` | writes the input files (no CAE), runs Abaqus, reads the peak; `DT_LBA=1` for the LBA check |
| `calibrate_dent.py` | gauge-depth calibration of the dent (shared with Case 03) |
| `make_dt_chart.py` | chart + `results_dt/dt_summary.csv` |
| `run_dt_DATACHECK_laptop.bat`, `run_dt_LBA_laptop.bat` | laptop checks |
| `run_NIGHT_*.bat`, `auto_stop_NIGHT.*`, `check_progress_NIGHT.*` | the two-part run (2 cores each), the watcher that stops a run after its peak, and a progress check |
| `run_EXT_*.bat`, `auto_stop_EXT.*`, `check_progress_EXT.*`, `run_dt_EXT_DATACHECK_laptop.bat` | the follow-up runs of section 7 (`DT_L` = tube length in diameters, `DT_MESH` = mesh factor) |
| `run_dt_LBA_RECHECK_laptop.bat` | runs the LBA check again into `results_dt_LBA_recheck/` |
| `results_dt/` | `dt_results.csv`, `dt_summary.csv`, `curve_<job>.csv` (moment vs. rotation), run logs |
| `results_dt_LBA/dt_lba.csv` | LBA results |
| `results_dt_long/`, `results_dt_mesh/` | follow-up results: `dt_results.csv`, `curve_<job>.csv`, run logs, watcher logs |
| `dt_long_vs_short.csv` | section 7 table: each tube with L = 4D against L = 2D, and FE / EN 2007 |
| `run_EXT2_*.bat`, `auto_stop_EXT2.*`, `check_progress_EXT2.*` | the second batch of follow-up runs |
| `run_S8_*.bat`, `auto_stop_S8.*`, `check_progress_S8.*`, `run_dt_S8_DATACHECK_laptop.bat` | section 8 runs (`DT_LOAD=AXIAL`) and the long perfect-tube re-runs (`DT_RIKS`, `DT_INC`) |
| `results_dt_axial/` | axial results: `dt_results.csv`, `dt_axial_summary.csv`, `curve_<job>.csv` (force vs. shortening), run and watcher logs |
| `make_dt_axial_chart.py` | axial chart `figures/chart_dt_axial.png` + `results_dt_axial/dt_axial_summary.csv` |

## 10. Sources

- EN 1993-1-6:2007, *Eurocode 3 – Strength and stability of shell structures*, Annex D (meridional buckling, quality classes).
- EN 10025-2, *Hot rolled products of structural steels* (yield stress by thickness).
- J.M. Rotter, J.G. Teng (1989), *Elastic stability of cylindrical shells with weld depressions*, Journal of Structural
  Engineering (ASCE) 115(5), 1244–1263, doi 10.1061/(ASCE)0733-9445(1989)115:5(1244).
- A.J. Sadowski, M. Seidel (2023), *8-MW wind turbine tower computational shell buckling benchmark. Part 2: Detailed
  reference solution*, Engineering Failure Analysis 148, 107133 (mesh rule and dent calibration).

## 11. How AI was used

Claude (Anthropic) wrote the Python scripts (input file, dent calibration, code check, charts) and the first draft of this
text. I set up the study, ran Abaqus, checked the logs and curves, and checked every number and picture.
