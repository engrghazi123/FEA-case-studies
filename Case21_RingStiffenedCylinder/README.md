# Case 21 – Ring-stiffened cylinder under external pressure: collapse strength vs. DNVGL-RP-C202

**Status (14 Dec 2026): complete – S25, S26 and L20 (laptop) results.** The first runs (S23, S24) let every node of the
loaded end move along the axis on its own; the pictures showed that the cylinder then crumpled at that end, so their
collapse pressures were 17–25 % too low (the plane end gives 21–33 % more). S25 keeps the loaded end plane (a rigid bulkhead, as in reality). The
numbers below are from S25 and S26 (the 10 mm dimple and the two oval runs, same plane end) and L20 (14 Dec: T 450
re-run with the plane end, and the 20 mm dimple moved to a middle bay).

**In one sentence:** I pressed a steel cylinder with ring stiffeners from the outside (like the column of a floater or a
subsea tank) until it collapsed in Abaqus and compared it with the DNV hand method. With a 20 mm starting dimple
Abaqus is **4 % below to 13 % above DNV** for the T rings, and for a light flat-bar ring it carries **2.2 times** the
DNV value: the DNV ring check is very much on the safe side there.

| Loaded end free (S23, replaced) | Loaded end plane (S25) |
|---|---|
| ![S23: collapse at the loaded end](figures/pic_S23_freeend_TEE300_dimple20_after_peeq.png) | ![S25: collapse in the shell bays](figures/pic_S25_TEE300_dimple20_after_peeq.png) |
| the cylinder crumples at the rim of the loaded end (largest plastic strain at z = 11.9 m) | the shell folds between the rings, in the same bays at both ends (z = 1.5 m) |

*T 300 rings, 20 mm dimple, end of the run; plastic strain (PEEQ, 0–0.02), deformation × 3.*

---

## 1. Why this problem

Columns of semi-submersibles and spar floaters, subsea tanks and pressure hulls are long steel cylinders with rings
inside. Under outside water pressure they can fail in two ways: the **shell buckles between two rings**, or a **ring
and the shell together** become oval and fail (DNV calls this "panel ring buckling"). DNVGL-RP-C202 gives hand formulas
for both. This case checks them with a full nonlinear shell model.

## 2. The model (Abaqus/Standard, written by a Python script, no Abaqus/CAE)

- **Cylinder (my picks):** radius 4 m (to the middle of the wall), wall 20 mm, 12 m long between two stiff bulkheads;
  steel S355, elastic – perfectly plastic, E = 210 GPa.
- **Four ring designs**, rings on the inside:

  | Name | Ring | Spacing |
  |---|---|---:|
  | FLAT_180x20 | flat bar 180 × 20 mm (a light ring) | 1000 mm |
  | TEE_300 | T: web 300 × 15, flange 150 × 20 | 1000 mm |
  | TEE_450 | T: web 450 × 18, flange 220 × 30 (a heavy ring) | 1000 mm |
  | TEE_300_L750 | T 300 as above | 750 mm |

- Shell, ring webs and ring flanges are all S4R shells, full 360° and full length: 336 elements around (75 mm),
  62.5 mm along, 4 elements across the web, 2 across each flange half: 79 000 – 95 000 shells.
- **Load:** outside pressure on the shell plus the end-cap force on one end (closed ends, as under water).
- **Ends:** the bulkheads hold the shell round; one end is also held along the axis. **The loaded end is kept plane**
  (S25): all its nodes move together along the axis, tied to one point that carries the whole end-cap force. In S23/S24
  every end node carried its own share of the force and could move on its own – see the pictures above.
- **Runs per design:**
  1. **LBA** (linear buckling of the perfect cylinder);
  2. **GMNIA** (Riks: large displacements, steel yielding, with a starting imperfection) – the collapse pressure is the
     highest load reached.
- **Starting imperfections:**
  - a **dimple** in the shape of the first LBA buckle (between the rings), 20 mm; for TEE_300 also 10 mm and 5 mm;
  - an **oval** shape of the whole cylinder, $w = 20\ \text{mm} \cdot \cos 2\theta \cdot \sin(\pi z/L)$ – the shape
    and size ($\delta_0 = 0.005\,r$) that the DNV ring check assumes – for FLAT_180x20 and TEE_300.

**The DNV hand check** (`dnv_ring_check.py`, characteristic values, $\gamma_M = 1$):
(a) shell buckling between rings, Sec. 3.4.2 (hydrostatic pressure); (b) panel ring buckling, Sec. 3.5.2.7,
Eq. (3.5.14) – (3.5.28). The formulas were read from the guideline pages (8 Dec check), not typed from memory.

## 3. Results (S25 + L20, loaded end plane)

| Ring design | LBA, perfect cylinder | Abaqus collapse, 20 mm dimple | DNV (what governs) | Abaqus / DNV | S23 (free end, replaced) |
|---|---:|---:|---:|---:|---:|
| Flat bar, 1 m | 1.853 MPa | **0.979 MPa** | 0.449 MPa (ring) | **2.18** | 0.788 MPa |
| T 300, 1 m | 1.895 MPa | **1.050 MPa** | 0.956 MPa (shell) | **1.10** | 0.820 MPa |
| T 300, 0.75 m | 2.956 MPa | **1.370 MPa** | 1.428 MPa (shell) | **0.96** | 1.031 MPa |
| T 450, 1 m | 1.945 MPa | **1.086 MPa** | 0.960 MPa (shell) | **1.13** | 0.825 MPa |

**Size of the dimple (T 300, rings 1 m apart):**

| Dimple | Abaqus collapse (S25, S26) | Abaqus / DNV (0.956 MPa) | S23/S24 (free end, replaced) |
|---:|---:|---:|---:|
| 20 mm | 1.050 MPa | 1.10 | 0.820 MPa |
| 10 mm | 1.093 MPa | 1.14 | 0.873 MPa |
| 5 mm | 1.149 MPa | 1.20 | 0.951 MPa |

**Oval shape of the whole cylinder, 20 mm (no dimple, S26):**
- FLAT_180x20: **1.733 MPa**, a clear peak (the load then drops to 1.29 MPa). That is **3.9 × the DNV ring check**
  (0.449 MPa), which assumes exactly this oval shape.
- TEE_300: 1.726 MPa, reached as a sudden buckle without a clear peak (more than 100 negative eigenvalues) – an upper
  limit, close to the buckling load of the perfect cylinder (1.895 MPa).
- The free-end values (S24: 1.757 and 1.740 MPa) are replaced; the plane end changes the oval runs by only 0.8–1.4 %,
  because the oval shape is largest in the middle of the cylinder, far from the ends.

![Collapse pressure against the dimple size](figures/chart_S23_dimple_size.png)

![Three ring designs against DNV](figures/chart_S23_fe_vs_dnv.png)

All five dimple runs (S25, S26) and the flat-bar oval run have a clear peak with a drop of more than 2 % after it.

**Where the cylinder collapses (S25 pictures, end of each run):**

| T 300, 20 mm dimple | Flat bar, 20 mm dimple | First buckling shape (LBA), T 300 |
|---|---|---|
| ![T 300](figures/pic_S25_TEE300_dimple20_after_peeq.png) | ![Flat bar](figures/pic_S25_FLAT_dimple20_after_peeq.png) | ![LBA mode 1](figures/pic_S25_TEE300_LBA_mode1.png) |
| shell folds between the rings | shell folds and the rings twist | largest in the bays next to the two ends |

- The collapse now happens **in the shell bays**, not at the end rim, and in the same way at both ends.
- It is in a bay close to an end (z = 0.7–1.5 m or 10.4–11.2 m), because the starting dimple has the shape of the
  first buckling mode, which is largest there.
- **Dimple in a middle bay (L20, 14 Dec):** the same 20 mm dimple shape (copied from the end bay, z 11–12 m) was moved
  to the middle bay (z 5–6 m); all other bays perfect. The cylinder then collapses at **1.273 MPa**, **21 % higher**
  than with the dimple next to the end (1.050 MPa), and 1.33 × DNV. The linear buckling pressures of the bays are
  almost equal (0.02 % apart), so this difference comes from the nonlinear behaviour: my reading is that the bulkhead
  holds the shell round at the end, which bends the shell in the end bays and makes them yield earlier. **The bay next
  to a bulkhead is the worst place for a dimple**, so the end-bay values in the tables are the right ones to compare
  with DNV.
- For the **flat bar** the rings themselves twist and become wavy: the ring takes part in the failure, which is the
  failure type the DNV ring check is about.

**What this shows:**

1. **The end condition matters a lot.** Letting each node of the loaded end move on its own made the cylinder
   17–25 % weaker, with the collapse at the wrong place. A plane end (rigid bulkhead) is the realistic model.
2. **For the T rings Abaqus and DNV are close.** With a 20 mm dimple Abaqus is 10 % (T 300) and 13 % (T 450) above
   DNV with 1 m rings, and 4 % below with 0.75 m rings. A much heavier ring (T 450 instead of T 300) adds only 3 %
   (1.050 → 1.086 MPa), and DNV agrees (0.956 → 0.960 MPa): the shell between the rings decides, not the ring. The 20 mm dimple is my pick (equal to the DNV out-of-roundness of the whole ring); for a
   0.75 m bay it is large compared with the bay, which is why that design is the one below DNV.
3. **Smaller dimple, higher strength:** 20 → 10 → 5 mm gives 1.050 → 1.093 → 1.149 MPa (+9 % in total), i.e. 1.10,
   1.14 and 1.20 × DNV.
4. **Rings closer together help:** 1 m → 0.75 m raises the collapse pressure by 30 % (Abaqus) and 49 % (DNV).
5. **For the light flat-bar ring DNV is far on the safe side.** DNV's ring check gives 0.449 MPa; Abaqus carries
   0.979 MPa with a 20 mm dimple and 1.733 MPa with the oval shape the check assumes. The DNV ring check is an elastic check that stops when the ring flange first yields
   under the growing oval shape; Abaqus follows the cylinder until it really collapses. I checked the DNV formulas
   against the guideline pages twice; the gap is a property of the hand method, not a typing error.

## 4. Checks

| Check | Result |
|---|---|
| Pressure direction | first test (7 Dec) pushed the shell outwards (all LBA eigenvalues negative): fixed; all LBA eigenvalues now positive |
| Peaks of the collapse runs (S25, S26, L20) | 8 of 9 with a clear peak and a drop of more than 2 %; the T 300 oval run is a sudden buckle (upper limit) |
| Middle-bay dimple input (L20 TEST) | mode 1 read from the S26 buckling result (1.8954 MPa, same as S25); dimple moved from bay 11 to bay 5, largest offset 20.00 mm; datacheck without errors |
| Where it collapses | pictures from the `.odb` files with the position of the largest plastic strain (S23: at the loaded end rim; S25: in the shell bays) |
| LBA modes | 4 equal or nearly equal eigenvalues (the same buckle turned around the cylinder) |
| DNV hand check | formulas compared with the guideline pages on 8 Dec; effective shell flange in $I_h$ corrected to Eq. (3.5.3) (ring check 0.451 → 0.449 MPa) |

## 5. What went wrong on the way

| Problem | Cause | Fix |
|---|---|---|
| Input check stopped | outside pressure on an element set was written with `*DSLOAD`, which needs a surface | `*DLOAD` with `P` for an element set |
| First test: negative eigenvalues, shell moved outwards | with this element node order a positive `P` pushes outwards | negative `P`; the sign is now checked in every test |
| Oval runs reported a "clear peak" | the script only looked at where the largest load came, not whether the load then dropped | a peak now also needs a drop of at least 2 % after it |
| Collapse always at the loaded end (S23, S24) | every node of that end carried its own end-cap force and could move along the axis on its own | the loaded end is kept plane, tied to one point that carries the whole force (S25); pictures checked |

## 6. Limits

- No welding residual stresses; no shape tolerances of real fabrication other than the two imperfection shapes.
- Rings and shell from one steel (S355), perfectly plastic.
- Only outside pressure (no axial force or bending from waves).
- The reason why the end bay is weaker than a middle bay (bending of the shell next to the bulkhead) is my reading of
  the results; I did not check it with a separate stress plot.

## 7. Files

| File | What it does |
|---|---|
| `ring_cylinder.py` | writes and runs the LBA and Riks jobs and reads the results (`RING_ONLY` selects jobs) |
| `dnv_ring_check.py` | the DNVGL-RP-C202 hand check → `results_ring/dnv_check.csv` |
| `run_S23_*.bat`, `run_S24_*.bat` | first runs (loaded end free, replaced) |
| `results_ring_S25/`, `results_ring_S26/`, `results_ring_L20/` | results with the loaded end plane: `ring_results_A/B.csv`, run logs (L20: A = middle-bay dimple, B = T 450) |
| `run_L20_TEST.bat`, `run_L20_A.bat`, `run_L20_B.bat` | laptop runs of 14 Dec (`RING_PLANE_END=1`; the middle-bay run reads mode 1 from an existing T 300 LBA result, set with `RING_LBA_ODB`) |
| `post/make_pictures_L18.py` | Abaqus/CAE without the window: pictures of the collapse and the position of the largest plastic strain |
| `post/make_S23_charts.py` | draws the two charts in `figures/` (S25 + S26 + L20) |
| `make_pictures.py`, `run_pictures_S23.bat` | Abaqus/CAE without the window: pictures of the buckle and the collapse from the `.odb` files |

```
abaqus python ring_cylinder.py
python dnv_ring_check.py
python post/make_S23_charts.py
```

## 8. What AI did and what I did

The input generator, the DNV hand check, the run scripts and the charts were written with an AI assistant (Claude).
I chose the checks, ran every analysis and compared every number.

## 9. References

1. DNVGL-RP-C202, *Buckling strength of shells*, July 2017, amended September 2018: Sec. 3.4.2 (shell buckling between
   rings, hydrostatic pressure) and Sec. 3.5.2 (panel ring buckling, Eq. 3.5.3 and 3.5.12 – 3.5.28).

The DNV documents are only cited; no text or figures from them are reproduced here.

*Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation.*
