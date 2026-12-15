# Case 03 – IEA 15 MW wind turbine tower: shell buckling (EN 1993-1-6), door opening and weld fatigue (DNV-RP-C203)

**In one sentence:** I used the method that I had checked against the 8-MW benchmark (Case 02, all load factors within
0.35 %) on the public IEA 15 MW reference tower, and asked: how much do the code dent, the way the load is spread
along the tower, a dent at the welds and a door opening change the buckling strength?

**Short answer (simplified load case, see the limits in Section 2):**

- **Without a dent the tower passes the design check by only 0.07 %** (load factor 1.486, needed 1.485).
  With the smallest dent the code allows (class A) the strength drops by 10 %, with class C by 28 %.
- **How the load is spread along the height matters more than the dent.** With the same 415 MNm at the base,
  wind spread along the tower instead of all at the top raises the class A strength by 23 % (1.342 → 1.647),
  and the buckle moves from 120 m down to 106 m.
- **A dent at every girth weld gives nearly the same strength as the buckling-shape dent**
  (−5.3 % and +1.4 % for class A, −3.4 % for class C).
- **Mesh and dent direction change the answer by less than 1 %.**
- **First natural frequency:** 0.179 Hz for tower + monopile clamped at the seabed (NREL report: 0.170 Hz).
- **Fatigue (step 8):** at the tower base the door, not a girth weld, limits the fatigue life. With the wind on the
  door side, the door with a frame can take only 59 % of the moment range of the worst girth weld (5–14 times shorter
  life at the same load). The frame lowers the peak stress by 32 %, but its weld is a weaker detail than a cut edge, so
  in fatigue the framed and the bare door end up close (83 against 76 MNm allowed at 10⁷ cycles).
- **Door opening:** the peak stress at a bare door is about 3 times the stress without a door (3.04 with the finest
  mesh; it still rises a little with mesh refinement), and an assumed door frame lowers it by about a quarter
  (24-26 % on the same mesh). In the buckling check (spread wind, class A dent at every weld) the bare door lowers the
  strength by 3.2 % (still passes); with the frame the strength is the same as without a door. With class C dents the
  door, with or without a frame, gives the same strength as no door (fails, like the tower without a door).

![Peak load factor of 7 nonlinear analyses](figures/chart_iea_scorecard.png)

---

## 1. Why this problem

Large wind turbine towers are thin steel tubes. Under wind the tower bends, one side is pressed together, and a thin
tube under pressure can suddenly **buckle**: the wall folds inward.

The European standard for steel shells, EN 1993-1-6, allows a check with a full nonlinear finite element analysis
that includes yielding, large deformations and a small built-in dent ("imperfection"). This is called **GMNIA**.
In Case 02 I checked my Abaqus scripts against a published reference solution for an 8-MW tower
(Sadowski & Seidel 2023). Here I use the same scripts on a bigger, public tower: the **IEA Wind 15 MW reference
turbine** (NREL report NREL/TP-5000-75698, 2020).

This is **not** a design check of that tower. The goal is to see which modelling choices change the answer, and by
how much.

## 2. The structure and the loads

| Item | Value |
|---|---|
| Tower | 129.4 m high, from z = 15 m to z = 144.4 m above sea level, modelled as 10 sections of constant wall thickness (13 m each, the last 12.4 m) |
| Diameter | 10.0 m at the base to 6.5 m at the top |
| Wall | 39.5 mm at the base to 20.8 mm (thinnest, 119–132 m) |
| Steel | $E = 200$ GPa, $\nu = 0.3$, $f_y = 345$ MPa, ideal elastic–plastic, $\rho = 7800$ kg/m³ × 1.07 (outfitting) |
| Rotor + nacelle | 1017 t at the top |
| Monopile (step 4 only) | 10 m diameter, from the seabed (z = −30 m) to z = 15 m, clamped at the seabed |

Geometry from the official IEA-15-240-RWT model files on GitHub (`WT_Ontology/IEA-15-240-RWT.yaml`), in `data/`.

**Load case (characteristic values, plus self-weight).** In every analysis all loads are scaled together by one
**load factor** (LPF). LPF = 1.0 means exactly this load.

| Load | Value | Source |
|---|---|---|
| Horizontal force at the top $F$ | 2.8 MN | peak rotor thrust, NREL report Fig. 3-1b (read from the chart, about ±5 %) |
| Moment at the top $M_{top}$ | 52.7 MNm | chosen so that the base moment is 415 MNm |
| Base moment | $M_{base} = M_{top} + F \cdot H = 52.7 + 2.8 \times 129.386 = 415.0$ MNm | storm maximum, NREL report Fig. 6-1 (DLC 6.3) |
| Vertical force at the top $V$ | 9.98 MN | 1017 t × 9.81 m/s² |

**Design check (simplified, as in Section 10.4 of the 8-MW paper, with $k_{GMNIA} = 1$):**

$$\text{LPF}_{GMNIA} \ \ge\ \gamma_F \cdot \gamma_{M1} = 1.35 \times 1.1 = 1.485$$

> **Important limit – do not drop it.** This load case combines the peak *operating* thrust (DLC 1.x) with the
> *storm* base moment (DLC 6.3, parked). These never happen together. Putting the moment in as a force and a moment at
> the top also puts more moment into the upper tower than real wind does: at z = 120 m the model has about 121 MNm.
> So this is a deliberately severe envelope. It shows how much the dent and the load shape matter.
> **It is not evidence that the IEA 15 MW tower is unsafe.** A real check needs the moment along the height from
> aeroelastic simulations (OpenFAST / HAWC2) for each design load case.

Because of this, step 3 adds a second load shape with **the same 415 MNm base moment**: thrust at the top, **no** top
moment, and the rest as wind pressure spread evenly over the tower surface (0.90 MN in total). At z = 120 m this gives
70 MNm instead of 121 MNm. In the text the two shapes are called **"harsh load"** and **"spread wind"**.

## 3. The model and the method (Abaqus/Standard 2024, fully scripted in Python)

- **Shell model** of the whole tower, S4R shell elements. The bottom edge is tied to a fully fixed centre point.
  The top edge is tied to a centre point (a stiff yaw-bearing flange) that carries the loads; in the frequency runs it
  also carries the 1017 t rotor–nacelle mass.
- **Three meshes:** 129 224, 294 096 and 516 200 elements. The main runs use the middle mesh (294 096 elements;
  176 elements around the tower). The finest mesh uses the same element-size rule as the 8-MW paper.
- **Analyses** (same names as in Case 02):

| Name | What it does (simple words) |
|---|---|
| **LA** | linear: small deformations, no yielding → reactions, deflection, stress (sanity check) |
| **LBA** | linear buckling: load factor at which the perfect, elastic shell would first buckle |
| **MNA** | plastic collapse: the steel yields through, no buckling |
| **GMNA** | large deformations + yielding, perfect shell |
| **GMNIA** | the same as GMNA, but with a small dent built into the shell |

**Solver.** MNA, GMNA and GMNIA use the arc-length (Riks) method. The result is the highest load factor reached.
A small watcher script stops a run when the load factor has stopped changing for 6 increments at the peak, so the
server is not blocked after buckling.

**Size of the dent (same rule as the 8-MW paper).** The dent shape is the first buckling mode from the LBA, scaled to
a largest radial displacement of 1. A straight gauge of length $\ell_{gx} = 4\sqrt{r\,t}$ is laid along the tower
over the buckle, and the dent depth measured by the gauge must equal the fabrication tolerance of
EN 1993-1-6:

$$\delta_0 = U_0 \cdot \ell_{gx}, \qquad U_0 = 0.006 \ / \ 0.010 \ / \ 0.016 \ \ \text{(class A / B / C)}$$

$$\text{SF} = s \cdot \delta_0 \cdot c_\delta, \qquad c_\delta = 1 / (\text{gauge depth of the unit mode})$$

At the buckle (z = 120 m, $r = 3357$ mm, $t = 20.8$ mm): $\ell_{gx} = 1058$ mm, $\delta_0 = 6.35 / 10.58 / 16.92$ mm,
$c_\delta = 0.542$ (outward, $s = +1$) and $0.532$ (inward, $s = -1$). This gives dent amplitudes of
**3.44 / 5.74 / 9.18 mm** for class A / B / C (outward). For comparison, the 8-MW paper has $c_\delta = 0.57 / 0.54$.
The dent is written directly into the node coordinates of the input file.

## 4. Step 1 – linear checks and linear buckling

| Mesh | Elements | Top deflection (mm) | Base moment error | Max. Mises stress | LBA $R_{cr}$ | Buckle at |
|---|---:|---:|---:|---:|---:|---|
| 0.50 | 129 224 | 1347.5 | 0.000 % | 213.2 MPa at 106.1 m | 4.1733 | z = 120.5 m |
| 0.75 | 294 096 | 1346.9 | 0.000 % | 216.0 MPa at 106.0 m | 4.1424 | z = 120.0 m |
| 1.00 | 516 200 | 1346.7 | 0.000 % | 217.7 MPa at 106.0 m | 4.1300 | z = 120.0 m |

Hand checks (computed by the script from the same input):

- tower mass 853.5 t (NREL report: 860 t);
- vertical base reaction 18.35 MN, within 0.005 %;
- beam-theory top deflection 1336.6 mm: the shell gives 0.75–0.81 % more, depending on the mesh (shear and ovalling, as expected);
- rough buckling estimate 3.90 at z = 119 m: the shell LBA gives 4.14 at z = 120 m.

The first buckle forms at **z = 120 m**, just above the weld at 119 m where the wall drops from 24.0 to 20.8 mm.

## 5. Step 2 – nonlinear buckling (harsh load, mesh 0.75)

| Run | Dent | Amplitude (mm) | Peak LPF | vs GMNA | Check (≥ 1.485) |
|---|---|---:|---:|---:|---|
| MNA (plastic limit) | – | – | 2.428 * | – | – |
| GMNA | none | – | **1.4861** | – | passes (by 0.07 %) |
| GMNIA | buckling mode 1, class A, outward | +3.44 | **1.3420** | −9.7 % | fails |
| GMNIA | buckling mode 1, class A, inward | −3.38 | 1.3368 | −10.0 % | fails |
| GMNIA | mode with its buckle at z = 106 m, class A | +19.91 | 1.3146 | −11.5 % | fails |
| GMNIA | buckling mode 1, class B | +5.74 | 1.1940 | −19.7 % | fails |
| GMNIA | buckling mode 1, class C | +9.18 | 1.0672 | −28.2 % | fails |

\* MNA reached the limit of 100 increments on a flat plateau (change about 1e-4 per increment), as in the 8-MW paper.

- **GMNA / MNA = 0.61:** buckling governs, not plastic collapse.
- The drops (−10 / −20 / −28 % for classes A / B / C) are close to the 8-MW benchmark (−9 / −21 / −30 %).

![Load against top deflection](figures/chart_iea_load_deflection.png)

![How the stress builds up](figures/iea_harsh_stress_stages.png)

## 6. Step 3 – checks, and a second load shape

### 6.1 Mesh and dent direction

![Mesh and dent direction change the answer by less than 1 %](figures/chart_iea_checks.png)

| Check | Result | Main run | Change |
|---|---:|---:|---:|
| GMNA, finest mesh (516 200 elements) | 1.4851 | 1.4861 | −0.07 % |
| GMNIA class A, finest mesh (dent recalibrated: 3.51 mm) | 1.3464 | 1.3420 | +0.33 % |
| GMNIA class B, dent inward | 1.1871 | 1.1940 | −0.58 % |
| GMNIA class C, dent inward | 1.0616 | 1.0672 | −0.52 % |
| LBA spread wind, finest mesh (step 5) | 5.8908 | 5.9464 | −0.94 % |

### 6.2 Spread wind instead of the harsh load (same 415 MNm at the base)

| Run | Harsh load | Spread wind | Change |
|---|---:|---:|---:|
| LBA $R_{cr}$ | 4.1424 (buckle at 120 m) | 5.9464 (buckle at 106 m) | +44 % |
| GMNA | 1.4861 | 1.9377 | +30 % |
| GMNIA, class A | 1.3420 – **fails** | 1.6473 – **passes by 11 %** | +23 % |
| Drop from GMNA to class A | −10 % | −15 % | |

![Same tower, same base moment, different answer](figures/chart_iea_load_shape.png)

![The weak spot moves](figures/iea_harsh_vs_wind.png)

Under the spread wind the first buckling mode is a smooth, wide dimple at z = 106 m. Because its shape is so smooth,
the gauge measures only 0.247 of its peak, so $c_\delta = 4.05$ and the dent amplitude for class A is 27.96 mm.
The depth that the 1150 mm gauge measures is still the class A tolerance (6.90 mm). On the finest mesh (step 5) the
same single dimple appears at the same height (106.15 m), so this shape is not a mesh effect.

## 7. Step 4 – natural frequencies

![First natural frequency, with and without the foundation](figures/iea_frequency_mode_shapes.png)

| Model | Shell, first bending mode | Beam model of the same structure | NREL report |
|---|---:|---:|---:|
| Tower alone, fixed at z = 15 m | 0.2401 Hz | 0.2413 Hz (−0.5 %) | – |
| Tower + monopile, clamped at the seabed (z = −30 m) | **0.1792 Hz** | 0.1799 Hz (−0.4 %) | 0.170 Hz |

Two meshes give the same frequencies (to 4 digits for mode 1). The rotor turns at 5.0–7.56 rpm, so the rotor band
**1P** is 0.083–0.126 Hz and the blade-passing band **3P** is 0.250–0.378 Hz. Tower + monopile sits 42 % above 1P
and 28 % below 3P. Our value is 5 % above the report because the seabed is fully clamped here (no soil) and no water
moves with the pile. The rotary inertia of the nacelle was estimated (about 2 % effect).

![Frequencies against the rotor bands](figures/chart_iea_frequencies.png)

## 8. Step 5 – video of the collapse

The two class A runs (harsh load and spread wind) were run again with a picture saved every 2 increments.
They reached the same peaks as before (1.3420 and 1.6473).

Video: [`figures/iea_tower_stress_video_smooth.mp4`](figures/iea_tower_stress_video_smooth.mp4) (27 s).

## 9. Step 6 – dent at the welds instead of the buckling shape

In a welded tower the most regular dent is the **weld depression**: an inward ring dent next to each
circumferential (girth) weld, caused by rolling the plates and by weld shrinkage (Rotter & Teng 1989).
So I also tried this dent shape (Rotter & Teng 1989, "type A"), at a weld at height $z_w$, with $x = z - z_w$:

$$w(x) = -d_0 \, e^{-\pi |x| / \lambda} \left[ \cos\left(\frac{\pi |x|}{\lambda}\right) + \sin\left(\frac{\pi |x|}{\lambda}\right) \right], \qquad \lambda = \frac{\pi \sqrt{r\,t}}{\left[ 3 (1 - \nu^2) \right]^{1/4}}$$

The size uses the **same gauge rule** as the buckling-shape dents ($\delta_0 = U_0 \cdot 4\sqrt{r t}$, thinner plate
at the weld). Two versions:

- **at every weld** – a ring dent at all 9 joints between the 10 model sections (where the wall thickness changes).
  The real tower has more girth welds (shorter plate rings); these are not modelled;
- **at one weld** – only at the weld where the buckle formed before (119 m for the harsh load, 106 m for the spread wind).

![A dent at every weld gives almost the same strength](figures/chart_iea_weld_depressions.png)

| Load | Dent | Peak LPF | vs buckling-shape dent | Check |
|---|---|---:|---:|---|
| Harsh | buckling shape, class A | 1.3420 | – | fails |
| Harsh | weld dent at every weld, class A | 1.2712 | −5.3 % | fails |
| Harsh | weld dent at 119 m only, class A | 1.4242 | +6.1 % | fails |
| Harsh | buckling shape, class C | 1.0672 | – | fails |
| Harsh | weld dent at every weld, class C | 1.0308 | −3.4 % | fails |
| Spread wind | buckling shape, class A | 1.6473 | – | passes |
| Spread wind | weld dent at every weld, class A | 1.6704 | +1.4 % | passes |
| Spread wind | weld dent at 106 m only, class A | 1.6882 | +2.5 % | passes |
| Spread wind | weld dent at every weld, class C | 1.3586 | – | fails |

- With a dent at every weld, the buckle forms **at a weld lower down** than before: at 106 m for the harsh load
  (instead of 120 m) and at 93 m for the spread wind (instead of 106 m). The most inward point and the largest
  plastic strain are at the weld line.
- A weld dent at only one weld is the mildest choice: the other welds are perfect, so it gives a higher strength.
- The pass/fail answer does not change between the two dent types. For the spread wind, class C fails (1.359).
- The buckling-shape dent with class C under the spread wind was not run.

## 10. Step 7 – a door opening near the base (linear stress and buckling)

The IEA reference design has **no door**, so the door and its frame are **assumed**:

- stadium shape (straight sides, half-circle top and bottom), 1.3 m wide and 2.6 m high, centre 3.5 m above the
  tower base, on the compressed side (the worst place);
- frame: a flat steel bar 300 × 80 mm standing radially around the opening (beam elements). Its two sides
  ($2 \times 300 \times 80 = 48\,000$ mm²) roughly replace the steel cut out by the door ($1300 \times 39.5 = 51\,350$ mm²).

Linear analysis (LA) at the characteristic load, spread wind, mesh 0.75 with small elements (40 mm) at the door edge:

| Model | Elements | Highest Mises stress at the door | Peak / mean stress without a door (141.7 MPa) |
|---|---:|---:|---:|
| No door | 294 096 | 156.7 MPa | 1.11 |
| Door, no frame | 313 529 | 395.9 MPa | 2.79 |
| Door, no frame, edge elements 20 mm | 385 321 | 415.6 MPa | 2.93 |
| Door, no frame, edge elements 10 mm (L21, 14 Dec) | 646 951 | 430.7 MPa | 3.04 |
| Door with a frame | 313 529 + 170 beams | 300.3 MPa | 2.12 |
| Door with a frame, edge elements 20 mm (L21, 14 Dec) | 385 321 + 334 beams | 307.2 MPa | 2.17 |

![A door frame takes about a quarter off the peak stress](figures/chart_iea_door.png)

- The frame lowers the peak stress by **24 %** (40 mm edge elements) and **26 %** (20 mm), each time compared on the
  same mesh. This result does not depend on the mesh.
- Mesh study of the bare door (14 Dec): each halving of the edge elements raises the peak, first by 5.0 % (40 → 20 mm)
  and then by 3.6 % (20 → 10 mm). The rise gets smaller but has not stopped, so the peak stress concentration at the
  bare door is **about 3** (3.04 with 10 mm elements) and **may still be a few percent higher**. The highest stress
  sits where the straight side meets the round top of the door (about y = 4.2 m), where the edge curvature changes
  suddenly. For a fatigue check one would use the hot-spot method (stresses read at fixed distances from the edge)
  rather than this single peak value.
- A linear analysis gives stresses above yield (345 MPa); in reality the steel yields locally at the door edge.

**Buckling with the door (GMNIA).** Same tower, spread wind, a weld dent at every girth weld (as in step 6), mesh 0.75
with the door (339 399 elements), Riks, 2 cores on the server:

| Model | Dent class | Peak load factor | vs no door | Check (≥ 1.485) |
|---|---|---:|---:|---|
| No door (step 6) | A | 1.6704 | – | passes |
| Door, no frame | A | 1.6170 | −3.2 % | passes |
| Door with a frame | A | 1.6707 | 0.0 % | passes |
| No door (step 6) | C | 1.3586 | – | fails |
| Door, no frame | C | 1.3614 | +0.2 % | fails |
| Door with a frame | C | 1.3587 | 0.0 % | fails |

- With class A dents a bare door costs 3.2 % of the buckling strength, and the frame gives all of it back.
- With class C dents the door makes no difference (0.0 % with a frame, +0.2 % without): the large weld dents control
  the strength, not the door.
- **Where the tower buckles** (pictures made on 8 Dec from the result files, class A, end of each run):
  - **Bare door:** the collapse goes right through the door. The wall folds on both sides of the opening, at the
    door height (largest plastic strain about 3.5 m above the base, at the door edge).
  - **Door with frame:** the door area stays clean (almost no plastic strain). The plastic strain starts higher up,
    at about 78 m (the last saved step of this run is increment 40, just before the peak at increment 44). The class C
    run with the frame, saved well past its peak, also has its largest plastic strain at about 78 m. That is why the
    strength with a frame is the same as without a door.
  - With class C dents the bare door again has its largest plastic strain at the door edge at the end of the run,
    but the peak load is the same as without a door: the weld dents decide the peak.

| Bare door, class A (end of run, deformation × 3) | Door with frame, class A (just before the peak, deformation × 10) |
|---|---|
| ![Bare door collapse](figures/pic_C03_door_A_end.png) | ![Door with frame](figures/pic_C03_doorframe_A_end.png) |

  *Plastic strain (PEEQ, 0–0.02), lower part of the tower seen from the door side.*
- The pass/fail answer is set by the dent class, not by the door: class A passes, class C fails, door or no door.
- The class C runs reached their peak at increment 33-34 and then followed the collapse until the solver stopped
  (door with frame) or the watcher stopped the run 15 % below the peak (bare door). Both are normal after the peak.

## 10b. Step 8 – fatigue of the door and the girth welds (DNV-RP-C203, L22, 15 Dec 2026)

**Question:** at the tower base, which detail limits the fatigue life: the door (with or without a frame) or a girth
weld? No fatigue load set for the IEA 15 MW tower is assumed. Instead, for each detail the result is the largest
**damage-equivalent base-moment range at 10⁷ cycles** that it can carry (constant amplitude, fatigue design factor 1).

**Model:** the step 7 / L21 model, linear, with the **bending load only** (thrust at the top + spread wind, 415 MNm at
the base, no self-weight and no rotor weight: they are constant and do not change the stress range). In a linear
model, stress range = stress × (moment range / 415 MNm). 7 runs on the laptop (4 cores, about 40 minutes in total):
no door, bare door and door with a frame with 20 mm and 10 mm edge elements, and the two 10 mm models with the wind
turned by 90°. The script writes node stresses around the door; the fatigue check is plain Python.

**Checks:** base reaction 415.0 MNm in every run (+0.00 %); axial stress without a door at the door height 130.71 MPa
against 130.70 MPa from beam theory $M/(\pi r^2 t)$; at the girth welds the FE stress is within 2 % of beam theory
(5 % at the cylinder–cone joint at 41 m, where the larger value is used). Halving the door-edge elements from 20 to
10 mm changes the bare-door edge stress by 3.0 % and the frame hot-spot stress by less than 0.1 %.
For the bare door, the stress along the straight sides is 2.45 × the nominal stress, close to the flat-plate value
of about 2.4 read from DNV-RP-C203 Fig. 3-2 (b/a = 0.5, r/b = 0.5); the peak of 2.97 × nominal sits where the
straight side meets the round end, where the edge curvature changes suddenly.

**DNV-RP-C203 rules used** (formulas read from the pages of the 2014 edition, DNVGL-RP-0005:2014-06):

| Detail | Stress | S-N curve (Table 2-1) |
|---|---|---|
| Bare door: flame-cut edge, no weld | stress at the edge from the FE model (includes the door SCF), Table A-1 | C (manual cut) or B2 (machine cut) |
| Door frame welded to the shell | hot-spot stress, method A: read-out at 0.5t and 1.5t from the edge, extrapolated to the edge, eq. (4.3.1) with α = 0.90 (manual weld, stress parallel to the weld, C2) | D |
| Girth welds with a thickness step | nominal axial stress × SCF from eq. (3.3.5) (one side flush, weld width L = t, misalignment equal to the 0.1 t already inside the curve) | D (welded in flat position), $t_{eff}$ from eq. (2.4.4) |

Thickness effect eq. (2.4.3) with $t_{ref}$ = 25 mm (door wall 39.5 mm: factor 1.096 for curve D, 1.023 for C).

**Results** (wind on the door side, 10 mm edge elements):

| Detail | Stress range per 415 MNm | Allowed range at 10⁷ cycles | Allowed base-moment range at 10⁷ cycles |
|---|---:|---:|---:|
| Door, no frame, manual flame-cut edge (C) | 387.8 MPa | 71.4 MPa | **76 MNm** |
| Door with a frame, weld hot spot (D) | 240.2 MPa | 48.0 MPa | **83 MNm** |
| Door, no frame, machine flame-cut edge (B2) | 387.8 MPa | 93.6 MPa | 100 MNm |
| Worst girth weld, 106 m, with 2 mm extra misalignment (SCF 1.386) | 175.1 MPa | 52.6 MPa | 125 MNm |
| Worst girth weld, 28 m (SCF 1.111) | 143.3 MPa | 48.8 MPa | 141 MNm |
| Door, no frame, wind turned 90° (C) | 113.9 MPa | 71.4 MPa | 260 MNm |
| Door with a frame, wind turned 90° (D) | 47.7 MPa | 48.0 MPa | 418 MNm |

![The door decides the fatigue life at the tower base](figures/chart_L22_fatigue_details.png)

- **The door decides, not the girth welds.** With the wind on the door side, the door with a frame can take only 59 %
  of the moment range of the worst girth weld. At the same load, the fatigue life changes with this ratio to the power
  m = 3 to 5, so the door lasts about **5 to 14 times shorter**.
- **A frame lowers the peak stress by 32 %, but it does not make the door much better in fatigue.** The frame needs a
  weld, and a weld (curve D, plus the thickness effect) is a weaker detail than a cut edge (curve C). Net result:
  83 MNm with a frame against 76 MNm for a bare door with a manual cut edge (and 100 MNm with a machine-cut edge).
  The frame is still needed for buckling (Section 10).
- **Where:** for the bare door the peak is at the corner where the straight side meets the round end; with a frame
  the peak moves onto the round ends (about 45° from the sides), and the sides carry only about the nominal stress.
- **Wind direction matters a lot:** with the wind turned by 90° the door is 3.4 × (bare) and 5.0 × (frame) less
  critical. A real check needs the moment ranges in all directions.
- **Girth welds:** the seven welds from 28 m to 106 m have almost the same allowed range (141–160 MNm), because the
  tower wall is sized for a nearly constant bending stress along the height (about 117–133 MPa at 415 MNm). The thickness steps
  are small (1.5–3.2 mm), so the SCFs are 1.07–1.20; 2 mm more misalignment than the curve contains raises the worst
  SCF to 1.39 and costs 12 % of the allowed range.

![Stress along the door edge](figures/chart_L22_door_edge.png)

![Stress around the door, bare door vs frame, wind 0° vs 90°, same colour scale](figures/chart_L22_door_compare.png)

The four pictures above use one colour scale (largest principal stress magnitude on the worse shell surface, 415 MNm,
10 mm edge mesh). Bare door, wind 0°: the vertical sides carry 388 MPa (3.0 × nominal) and the bottom/top apex about
237 MPa on one surface (local shell bending at the cut-out). With the frame the peak drops to 264 MPa (2.0 ×) and moves
to the corners where the arcs meet the straight sides. With the wind turned 90° the door sits near the neutral axis and
carries mainly shear: 114 MPa (bare) and 53 MPa (frame), at the 45° corners. Script: `make_L22_compare.py`.

**Limits:** door, frame, weld width and misalignment are **assumed**; linear shell model without the weld geometry;
one moment shape (spread wind) and two wind directions; no fatigue design factor and no fatigue load spectrum. The
2024 edition of DNV-RP-C203 adds a new D curve for monopile girth welds (Mehmanparast & Lotsberg 2025); it is not used
here (the tower welds use the generic curve).

## 11. What the results mean

1. **The load shape matters more than the dent.** With the same base moment, moving the load from the top into the
   tower height raises the strength by 23–30 % and moves the buckle 14 m down. A dent changes the strength by
   10–28 %. So the moment **along the height** must come from real load simulations before any verdict.
2. **The code dent matters a lot.** A 3.4 mm dent in a 21 mm wall takes 10 % off; class C takes 28 % off.
   This matches the 8-MW benchmark.
3. **Two ways of building the code dent give nearly the same answer here.** A ring dent at every weld and a
   buckling-shape dent differ by −5.3 % to +1.4 %, and the pass/fail answer is the same.
4. **The numbers are stable.** Mesh and dent direction change the load factor by less than 1 %.
5. **Frequencies are reasonable.** 0.179 Hz against 0.170 Hz in the report, with a simpler (clamped) foundation.
6. **In fatigue the door is the weak point at the tower base.** Even with a frame it can take only 59 % of the
   moment range of the worst girth weld (5–14 times shorter life at the same load), when the wind is on the door side.

## 12. What went wrong on the way (and how it was fixed)

| Problem | Cause | Fix |
|---|---|---|
| Three runs stopped in increment 1 (finest-mesh GMNIA, spread-wind GMNA and GMNIA) | a moment residual of about 8 Nmm at the top reference point (round-off) did not meet the default tolerance | re-run with `*Controls, field=rotation` and an average moment of 4000 Nmm (run names ending in `r`) |
| Riks runs kept going after the peak and blocked the server | the solver follows the collapse path | a watcher stops a run when the load factor is flat for 6 increments; the peak is already stored |
| MNA did not reach a clear peak | 100 increments, still rising by 1e-4 per increment | reported as the value at increment 100, as in the 8-MW paper |
| First door script could not find the door edges to cut | geometry selection of the cut edges | rewritten (versions kept in `_archive`) |
| Large spread-wind dent (27.96 mm) looked wrong | the mode is very smooth, so the gauge sees only 0.247 of its peak | checked: the gauge depth is exactly the class A tolerance; the finest mesh gives the same shape |
| L22: girth-weld stresses on the cones looked wrong (56 MPa instead of about 120 MPa at 41 m) | on the conical sections the default shell axes are not hoop/axial and differ between neighbouring elements, so averaging S11 or S22 at a node mixes directions | use S11 + S22 (does not depend on the axes; hoop stress is about 0 there); then FE and beam theory agree within 2 % |

## 13. Files and how to run

| Step | Script | What it does | Results |
|---|---|---|---|
| 1 | `iea15mw_step1_LA_LBA.py` | LA + LBA, 3 meshes | `results_step1/` (`la_results.csv`, `lba_results.csv`, `summary.txt`) |
| 2 | `iea15mw_step2_nonlinear.py`, `calibrate_dent.py` | MNA, GMNA, 5 × GMNIA (harsh load) | `results_step2/` (`nonlinear_results_*.csv`, `curve_*.csv`) |
| 3 | `iea15mw_step3_checks.py` | finest mesh, spread wind, inward dents | `results_step3/` |
| 4 | `iea15mw_step4_frequency.py` | natural frequencies, tower and tower + monopile | `results_step4/frequencies.csv` |
| 5 | `iea15mw_step5_video.py` | re-runs with more frames; LBA spread wind on the finest mesh | `results_step5/` |
| 6 | `iea15mw_step6_weld.py` | weld dents, 6 GMNIA runs | `results_step6/` (incl. `step6_buckle_location.csv`) |
| 7 | `iea15mw_step7_door.py` | door with and without a frame: LA (with the mesh study: `IEA_STAGE=LA`, jobs `DOOR_LA_fine4`, `DOORFR_LA_fine`; table `results_step7_LA/door_la_mesh_study.csv`), and GMNIA with class A and class C weld dents | `results_step7_LA/`, `results_step7/`, `results_step7_C/` |
| 8 | `iea15mw_L22_fatigue.py` (`IEA_STAGE=FAT`), `post_L22_fatigue.py`, `make_L22_charts.py`, `make_L22_compare.py` | fatigue: linear runs with the bending load only, stress tables, DNV-RP-C203 check (plain Python + numpy/scipy) | `results_L22/` (`fatigue_L22.csv`, `girth_welds_L22.csv`, `fatigue_summary_L22.txt`, `door_edge_*.csv`) |
| charts | `make_iea_charts.py`, `make_load_shape_chart.py`, `make_freq_chart.py`, `make_iea_step3_6_7_charts.py` | charts in `figures/` from the result tables (Python + matplotlib) | `figures/` |
| pictures | `make_iea_pictures_v4.py`, `make_iea_freq_pictures.py` | stress frames and mode shapes from the `.odb` files (`abaqus python`); the pictures and the video in `figures/` are made from these frames | `figures/` |

Data: `data/iea15mw_tower_geometry.csv`, `data/iea15mw_monopile_geometry.csv`, `data/iea15mw_load_case.csv`.
The nonlinear (Riks) runs used 2 cores each and took about 1–3 hours per run.
Large Abaqus files (`.odb`, `.dat`, …) are not stored in this repository.

## 14. What AI did and what I did

The Abaqus Python scripts, the result tables and the charts were written with an AI assistant (Claude).
I chose the steps and the checks, ran every analysis on the server, checked every number against the result files,
and decided how each problem in Section 12 was fixed.

## 15. References

1. E. Gaertner et al. (2020). *Definition of the IEA Wind 15-Megawatt Offshore Reference Wind Turbine.*
   NREL/TP-5000-75698, National Renewable Energy Laboratory.
2. IEA Wind TCP Task 37. *IEA-15-240-RWT* model files, GitHub: IEAWindTask37/IEA-15-240-RWT
   (`WT_Ontology/IEA-15-240-RWT.yaml`).
3. A.J. Sadowski, M. Seidel (2023). *8-MW wind turbine tower computational shell buckling benchmark. Part 2:
   Detailed reference solution.* Engineering Failure Analysis 148, 107133. Open access (CC BY 4.0).
4. EN 1993-1-6 / prEN 1993-1-6. *Eurocode 3 – Design of steel structures – Part 1-6: Strength and stability of
   shell structures.*
5. J.M. Rotter, J.G. Teng (1989). *Elastic stability of cylindrical shells with weld depressions.*
   Journal of Structural Engineering 115(5), 1244–1263.
6. DNV GL (2014). *DNVGL-RP-0005 (RP-C203): Fatigue design of offshore steel structures*, June 2014 edition
   (S-N curves Table 2-1, eq. 2.4.3/2.4.4, 3.3.5, 4.3.1, Tables A-1 and A-3). Newer editions exist (2021, 2024).
7. A. Mehmanparast, I. Lotsberg (2025). *Advances in fatigue design of circumferential welds in offshore wind turbine
   monopile support structures.* Open access (University of Strathclyde repository).

All figures in this folder are my own, made from my own results.

*Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation.*
