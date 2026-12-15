# Case 14 – Surface crack in a plate: 3D stress intensity factors vs. Newman–Raju and NASA results

**Status (5 Dec 2026): done** (9 crack shapes, 2 loads, mesh check, and a second check against the original NASA
3D finite-element results, Section 4.4).

**In one sentence:** I modelled a half-elliptical surface crack in a 20 mm steel plate in Abaqus and compared the stress
intensity factor K at every point of the crack front with the Newman–Raju (1981) equation, the formula behind the
surface-crack solutions in BS 7910 and API 579. Under tension Abaqus agrees within about ±5 % (deepest point of the
deepest cracks −3 to −8 %); under bending it agrees for shallow cracks, but for deep cracks Abaqus is up to 16 % (of the
peak K) higher in the middle of the front. A second check against the original NASA finite-element results (the data
the formula was fitted to) shows that this gap belongs to one shape, the long, deep crack ($a/c$ = 0.2, $a/t$ = 0.8),
under both loads; for the other shapes Abaqus and NASA agree within 0.3–3.5 %.

![K along the crack front, tension](figures/chart_sc_tension.png)

| Crack plane with the mesh (a/c 0.5, a/t 0.5, tension) | Crack opened (movement × 300, mirrored to the full crack) |
|---|---|
| ![Crack plane mesh](figures/pic_C14_crackplane_mesh_maxp.png) | ![Crack opened](figures/pic_C14_crack_open_x300_maxp.png) |

*Largest principal stress (MPa, colour scale 0–400 for 100 MPa remote tension). Left: the crack face (dark blue, no
stress) and the rings of small elements around the crack front, with the stress peak right on the front. At a crack
tip the stress is in theory infinite, so the peak value in the picture (about 1100–1500 MPa) depends on the mesh and
means nothing on its own; the result is K along the front, compared below with Newman–Raju and the NASA FE results.*

---

## 1. Why this problem

Surface cracks (at welds, from corrosion pits or fatigue) are the most common cracks in plates, pipes and tubular
joints. Fitness-for-service checks use handbook formulas for K, and the most used one is the Newman–Raju equation,
fitted to 3D finite element results in 1981. This case checks a scripted 3D model against it, over the range
where the formula is meant to be used.

## 2. The problem and the formula

A flat plate, thickness $t$ = 20 mm, half-width $b$, with a half-elliptical crack at the surface: depth $a$, half-length
$c$ at the surface. The point on the crack front is given by the parametric angle $\phi$ of the ellipse
($\phi$ = 0 at the plate surface, 90° at the deepest point). Newman & Raju (1981):

$$K = \left(\sigma_t + H\,\sigma_b\right)\sqrt{\frac{\pi a}{Q}}\;F\!\left(\frac{a}{c},\frac{a}{t},\frac{c}{b},\phi\right),
\qquad Q = 1 + 1.464\left(\frac{a}{c}\right)^{1.65}$$

with $F = \left[M_1 + M_2 (a/t)^2 + M_3 (a/t)^4\right] g\,f_\phi\,f_w$ and the bending factor $H$ as given in the paper.
The paper states an accuracy of about ±5 % for $0 < a/c \le 1$, $a/t < 0.8$ and $c/b < 0.5$.

Crack shapes: $a/c$ = 0.2, 0.5, 1.0 × $a/t$ = 0.2, 0.5, 0.8 (9 cracks), $c/b$ = 0.2. Two loads: tension
$\sigma_t$ = 100 MPa, and bending $\sigma_b$ = 100 MPa (+ at the cracked surface). The results below show the
geometry factor $K/(\sigma\sqrt{\pi a/Q})$.

## 3. The model (Abaqus 2024, fully scripted)

- **Quarter model** with two symmetry planes: the crack plane and the plane through the deepest point. Half-height of
  the plate $h = 5c$ (at least 2.5 $t$), half-width $b = 5c$.
- **Mesh written by the script itself** (no Abaqus/CAE): 20-node bricks (C3D20R) in "elliptic" coordinates around the
  crack, a layer of square elements along the outward normal of the front, then a smooth blend to the plate edges.
  Every element is checked in Python before the run (no zero or negative volume at any integration point).
- **Loads:** step 1 tension (pressure on the plate end), step 2 bending (linear pressure through the thickness).
- **K from Abaqus:** J-integral and K (interaction integral, `TYPE=K FACTORS`), 6 contours, `SYMM`, at **every** node
  of the front (corner and mid-side nodes: needed for 20-node elements, see Section 7). Contour 1 is not used; K is
  the mean of contours 2–6.
- Fine mesh (main results): 23 712 elements, 100 673 nodes, about 1.5–2 minutes per crack on 4 cores of a laptop.

## 4. Results

### 4.1 Tension

| a/c | a/t | Surface point: Abaqus / NR | Deepest point: Abaqus / NR | Largest difference along the front (% of peak K) |
|---:|---:|---|---|---|
| 0.2 | 0.2 | 201.9 / 199.2 (+1.4 %) | 394.8 / 399.8 (−1.3 %) | −4.7 / +0.7 |
| 0.2 | 0.5 | 428.5 / 429.1 (−0.1 %) | 826.9 / 808.0 (+2.3 %) | −5.7 / +2.4 |
| 0.2 | 0.8 | 838.0 / 791.3 (+5.9 %) | 1274.3 / 1336.5 (−4.7 %) | −4.7 / +3.5 |
| 0.5 | 0.2 | 251.6 / 258.1 (−2.5 %) | 321.7 / 327.6 (−1.8 %) | −2.0 / +1.1 |
| 0.5 | 0.5 | 482.7 / 489.8 (−1.5 %) | 570.7 / 583.3 (−2.2 %) | −2.2 / +2.2 |
| 0.5 | 0.8 | 794.0 / 783.8 (+1.3 %) | 771.0 / 837.2 (−7.9 %) | −7.9 / +5.0 |
| 1.0 | 0.2 | 256.4 / 264.9 (−3.2 %) | 236.9 / 237.8 (−0.4 %) | −3.2 / +3.6 |
| 1.0 | 0.5 | 448.6 / 465.3 (−3.6 %) | 392.0 / 391.8 (+0.1 %) | −3.6 / +3.5 |
| 1.0 | 0.8 | 652.0 / 686.7 (−5.1 %) | 504.6 / 518.7 (−2.7 %) | −5.1 / +2.2 |

K in MPa·√mm (divide by 31.6 for MPa·√m). NR = Newman–Raju.

- Agreement within ±5 % along the whole front for 6 of the 9 cracks; the other 3 reach −5.1 %, −5.7 % and −7.9 % (of the peak K) at their worst point.
- For the deep cracks ($a/t$ = 0.8) Newman–Raju is **higher** than Abaqus at the deepest point (Abaqus −3 % to −8 %), so the
  formula is on the safe side there.

### 4.2 Bending

![K along the crack front, bending](figures/chart_sc_bending.png)

- Shallow cracks ($a/t$ = 0.2) and the half-round crack ($a/c$ = 1.0): within −4 % to +9 % of the peak K.
- **Long, deep cracks** ($a/c$ = 0.2 with $a/t$ = 0.5 and 0.8; $a/c$ = 0.5 with $a/t$ = 0.8): Abaqus is up to **16 %
  of the peak K higher** than Newman–Raju in the middle part of the front (φ about 15–60°). The difference is the same
  on the normal and the fine mesh, so it is not a mesh effect.
- For $a/c$ = 1.0, $a/t$ = 0.8 the bending K becomes negative near the deepest point (the crack tip is in the
  compressed half of the plate); both methods show this.

### 4.3 Mesh check

![Mesh check](figures/chart_sc_mesh.png)

| Crack | Coarse (3 696 el.) | Normal (9 072) | Fine (23 712) |
|---|---|---|---|
| a/c 0.5, a/t 0.5, tension, largest difference | −2.7 / +1.1 % | −2.2 / +1.6 % | −2.2 / +2.2 % |
| a/c 0.2, a/t 0.8, tension, largest difference | −19.4 / +1.8 % | −8.9 / +4.3 % | −4.7 / +3.5 % |

- The middle crack is converged already on the coarse mesh (largest difference within 0.6 % of the fine mesh).
- The long, deep crack needs the fine mesh: on the coarser meshes K jumps up and down near the plate surface
  (saw-tooth), because the front curves strongly there compared with the element size. Even the fine mesh shows a small
  ripple (about ±3 %) there.

### 4.4 Second check: the original NASA finite-element results

The Newman–Raju equation was fitted to 3D finite-element results that Newman and Raju published in NASA Technical
Paper 1578 (1979). Its Table I gives $F = K/(S\sqrt{\pi a/Q})$ at 9 points along the front, for tension and bending,
for a plate with **the same proportions as here** ($c/b$ = 0.2, $c/h$ = 0.2, $\nu$ = 0.3). Four of the nine crack shapes
of this case are in that table. I typed the values in from the report (`nasa_tp1578_table1.csv`) and checked them
against the page image; the NASA report is a US Government work and free to use.

![Abaqus against the NASA finite-element results](figures/chart_sc_nasa_fe.png)

Largest difference between the 7 inner points of the front, as % of the peak K (the two end points are left out
because K at the free surface is not well defined in any model):

| Crack | Load | Abaqus − NASA FE | Newman–Raju equation − NASA FE |
|---|---|---:|---:|
| a/c 0.2, a/t 0.2 | tension | 1.7 % | 4.4 % |
| a/c 0.2, a/t 0.2 | bending | 3.5 % | 4.3 % |
| a/c 1.0, a/t 0.2 | tension | 0.3 % | 1.2 % |
| a/c 1.0, a/t 0.2 | bending | 0.4 % | 2.5 % |
| a/c 1.0, a/t 0.8 | tension | 1.3 % | 2.1 % |
| a/c 1.0, a/t 0.8 | bending | 2.5 % | 3.7 % |
| **a/c 0.2, a/t 0.8** | **tension** | **+7.3 %** | 6.2 % |
| **a/c 0.2, a/t 0.8** | **bending** | **+12.9 %** | 5.8 % |

- For three of the four shapes, Abaqus is closer to the NASA finite-element results than the equation is.
- For the long, deep crack, Abaqus is **higher** than the NASA results in the middle of the front, under **tension
  and bending** alike (by up to 7 % and 13 % of the peak K). So the bending gap in Section 4.2 is not a weakness of the
  bending part of the formula alone: about 6 points of it are the fit of the equation, and the rest is a difference
  between the two finite-element models for this one shape.
- Which of the two models is closer to the truth for this shape cannot be decided from these two sources alone. Two
  facts point to the NASA model: it had only 4 300–4 800 degrees of freedom (the computers of 1979), and the report
  itself says that published solutions for exactly this shape differed by 50–100 % at the time. This model has about
  300 000 degrees of freedom and gives the same values on the normal and the fine mesh. A third, modern solution for this
  shape (for example the tabulated 3D results behind API 579, Annex 9B) would settle it.

## 5. What it means

1. **The scripted 3D crack model works**: under tension it reproduces Newman–Raju within the formula's own accuracy
   (about ±5 %) for most cracks.
2. **Deep cracks under tension:** at the deepest point Newman–Raju gives 3–8 % more than Abaqus, so it is conservative.
3. **Long, deep cracks** ($a/c$ = 0.2, $a/t$ = 0.8, the edge of the formula's range) are the one place where the
   results disagree: Abaqus is up to 16 % (of the peak K) above the formula under bending. The check against the
   original NASA finite-element results (Section 4.4) shows that this is a difference between the two 3D models for this
   one shape, under tension and bending alike, and not a bending problem; for the other shapes Abaqus agrees with the
   NASA results within 0.3–3.5 %. For an assessment of a long, deep crack I would not rely on the formula alone.
4. **Long cracks need a fine mesh** near the surface; a mesh check on the hardest shape is essential.

## 6. Checks

| Check | Result |
|---|---|
| J from the 6 contours | contours 2–6 agree within about 2 % (checked in the `.dat` file of the test run) |
| K from J ($K=\sqrt{EJ/(1-\nu^2)}$) vs Abaqus K (interaction integral) | median difference 0.0 %; up to +4.6 % at a few points near the plate surface (fine mesh, tension) |
| Element quality | every element checked in Python before the run (Jacobian at all 27 integration points > 0) |

## 7. What went wrong on the way

| Problem | Cause | Fix |
|---|---|---|
| K 40–75 % too low, jumping up and down from point to point | only the corner nodes of the front were given; 20-node elements need every front node (corner and mid-side) | all front nodes given |
| "Volume of 324 elements is zero or negative" for some crack shapes | the bend of the mesh mapping (normal layer → outer blend) fell inside a row of elements | the bend is put exactly on an element boundary; a Python check of all elements (same test as Abaqus) added |
| Saw-tooth K near the surface for $a/c$ = 0.2 | normal mesh too coarse where the front curves strongly | fine mesh for all main results |

## 8. Files

| File | What it does |
|---|---|
| `surface_crack_study.py` | writes the mesh and the input files, runs Abaqus, reads J and K, compares with Newman–Raju (`abaqus python surface_crack_study.py`) |
| `run_L14_TEST.bat`, `run_L14_ALL.bat` | one quick test run / all runs (skips finished runs) |
| `make_L14_charts.py` | the three charts (normal Python 3 with matplotlib) |
| `compare_nasa_tp1578.py` | second check against the NASA TP-1578 Table I results; writes `results_crack3d/nasa_tp1578_comparison.csv` and `figures/chart_sc_nasa_fe.png` |
| `nasa_tp1578_table1.csv` | the NASA Table I values used (4 crack shapes × tension and bending, typed in from the report) |
| `results_crack3d/front_results.csv` | J, K and Newman–Raju at every front point of every run |
| `results_crack3d/summary.csv` | one line per run |
| `figures/` | the charts |

Large Abaqus files (`.odb`, `.inp`, …) are not stored in this repository.

## 9. What AI did and what I did

The mesh generator, the input files, the comparison and the charts were written with an AI assistant (Claude). I chose
the case, ran every analysis on my laptop and checked the results.

## 10. References

1. J.C. Newman Jr., I.S. Raju (1981). *An empirical stress-intensity factor equation for the surface crack.*
   Engineering Fracture Mechanics 15(1–2), 185–192.
2. J.C. Newman Jr., I.S. Raju (1979). *Analyses of surface cracks in finite plates under tension or bending loads.*
   NASA Technical Paper 1578 (Table I). https://ntrs.nasa.gov/citations/19800005257
3. BS 7910:2019, *Guide to methods for assessing the acceptability of flaws in metallic structures* (Annex M).
4. API 579-1/ASME FFS-1, *Fitness-For-Service* (Annex 9B).
