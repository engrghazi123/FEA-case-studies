# Case 20 – Stiffened steel deck panel: ultimate strength in compression vs. DNV-CG-0128

**Status (8 Dec 2026): done.** 9 runs (Abaqus/Standard, Riks), post-processing and charts on the laptop.

**In one sentence:** I pushed four steel deck panels with three stiffeners each until they collapsed, in Abaqus with
large displacements, steel yielding and built-in imperfections, and compared the highest average stress with the
DNV-CG-0128 hand method. The weaker of the two Abaqus runs of each panel is **4–8 % below DNV** in all four panels.

![Abaqus against DNV](figures/chart_S22_fe_vs_dnv.png)

---

## 1. Why this problem

Ship decks, hull bottoms, offshore platform decks and the walls of floating wind foundations are made of flat plates
with long stiffeners welded on one side. Under compression such a panel fails by a mix of plate buckling, column
buckling of the stiffener with its plate, and twisting of the stiffener (tripping). DNV-CG-0128 (Buckling, Appendix E
[3.3]) gives load–end shortening curves for each of these modes; the lowest peak is the strength of the panel.
This case checks that hand method with a full nonlinear shell model, as a designer would do for an important panel.

## 2. The panels (my picks, steel S355, $f_y$ = 355 MPa)

| Panel | Plate | Stiffener | Span between frames |
|---|---|---|---:|
| P1 | 800 × 15 mm per stiffener | T: web 250 × 10, flange 100 × 14 | 3.0 m |
| P2 | 800 × **11** mm | T: web 250 × 10, flange 100 × 14 | 3.0 m |
| P3 | 800 × 15 mm | **flat bar 200 × 14** | 3.0 m |
| P4 | 800 × 15 mm | T: web 250 × 10, flange 100 × 14 | **4.5 m** |

## 3. The model (Abaqus/Standard, written by a Python script, no Abaqus/CAE)

- **Three stiffeners** with a plate width of 3 × 800 mm; the long edges are half-way between stiffeners and act as
  symmetry lines.
- **Ends = transverse frames:** plate held vertically, stiffener held sideways; each end section stays plane but may
  rotate (simple support). This is done with one linear equation per end node to a reference point at the centroid
  of the cross-section.
- All parts are S4R shells (plate, web, flange): 50 mm along the span, 16 elements across each plate field
  (3 960 – 7 020 shells). P1 also with a mesh twice as fine in each direction (18 720 shells).
- Steel: elastic – perfectly plastic, E = 210 GPa, no residual stresses.
- **Imperfections** at the smallest size DNV-CG-0128 (Sec. 6 [5.4]) asks for:
  - plate: s/200 = 4 mm, in half-waves about as long as they are wide (zero at the stiffeners);
  - stiffener with its plate: bow of l/1000 (3 or 4.5 mm) over the span;
  - stiffener sideways (tripping): l/1000 at the flange.
- Every panel is run twice: **bow towards the plate side** and **bow towards the stiffener side**.
- **Load:** one end is pushed with the Riks method (arc length), so the run can follow the load down after the peak.
  The load factor is the average stress / $f_y$; the peak load factor gives the ultimate average stress.

**The DNV hand check** (`dnv_panel_check.py`) evaluates the four curves of DNV-CG-0128 App. E [3.3.3]–[3.3.6] for
strains from 0 to 3 × yield: beam-column buckling, torsional buckling (with $\sigma_{ET}$ from Sec. 3 [3.3.4]),
local buckling of a flanged web and of a flat bar. All stresses are averaged over the stiffener plus its plate width,
the same quantity as in Abaqus.

## 4. Results

| Panel | Abaqus, bow to plate | Abaqus, bow to stiffeners | DNV-CG-0128 (mode) | Weaker Abaqus / DNV |
|---|---:|---:|---:|---:|
| P1 | 267.2 MPa (0.753 $f_y$) | 258.8 MPa (0.729 $f_y$) | 282.0 MPa (beam-column) | **0.92** (−8.2 %) |
| P2 | 242.3 MPa (0.682 $f_y$) | 233.2 MPa (0.657 $f_y$) | 246.4 MPa (torsional) | **0.95** (−5.3 %) |
| P3 | 264.8 MPa (0.746 $f_y$) | 247.1 MPa (0.696 $f_y$) | 257.9 MPa (beam-column) | **0.96** (−4.2 %) |
| P4 | 264.2 MPa (0.744 $f_y$) | 248.1 MPa (0.699 $f_y$) | 269.2 MPa (beam-column) | **0.92** (−7.8 %) |

![Load against end shortening](figures/chart_S22_curves.png)

**At the peak load** (von Mises stress in MPa, bow towards the stiffeners, deformation × 10, same colour scale 0 to 355):

| P1, 15 mm plate | P2, thinner plate |
|---|---|
| ![P1 at the peak load](figures/pic_S22_P1_BS_peak_mises.png) | ![P2 at the peak load](figures/pic_S22_P2_BS_peak_mises.png) |

Most of the plate has reached the yield stress (red), and the plate between the stiffeners has buckled in waves.

**What the collapse looks like** (Abaqus, end of the run, bow towards the stiffeners, deformation × 3, colour =
plastic strain PEEQ, largest value through the thickness):

![P1 after collapse](figures/pic_S22_P1_BS_after_peeq.png)
*P1 (T stiffeners): one buckle across all three stiffeners at the same place along the span; the webs fold sideways
and the plate yields around each fold (largest plastic strain 0.116).*

![P3 after collapse](figures/pic_S22_P3_BS_after_peeq.png)
*P3 (flat bars): the same kind of buckle; the flat bars bend sideways with less yielding (largest plastic strain 0.045).*

| P2 (thinner plate) after collapse | P4 (longer span) after collapse |
|---|---|
| ![P2 after collapse](figures/pic_S22_P2_BS_after_peeq.png) | ![P4 after collapse](figures/pic_S22_P4_BS_after_peeq.png) |

P2 and P4 fail in the same way: one buckle line across all three stiffeners (largest plastic strain 0.159 and 0.097).

**What this shows:**

1. **DNV and Abaqus agree within 8 %.** The DNV curves are a little on the unsafe side for these panels: the weaker
   Abaqus run is 4–8 % lower in every panel. For a design check this is a useful number to know.
2. **The bow towards the stiffeners always governs.** It is 3–7 % weaker than the bow towards the plate in all four
   panels. If only one direction is run, it should be this one – but running both costs little and is safer.
3. **The thinner plate (P2) costs 10 %** (233 against 259 MPa): the thinner plate buckles earlier and carries less.
   For P2 DNV finds twisting of the stiffener (torsional buckling) governing, not column buckling.
4. **The flat bar (P3) is the most sensitive to the bow direction** (−7 %): a flat bar has no flange to stiffen it
   sideways.
5. **The longer span (P4) is 4 % weaker than P1** in both Abaqus and DNV: column buckling grows with the span.
6. **All panels reach their peak at about the yield shortening** (end shortening ≈ $f_y\,l/E$ = 5.1 mm for 3 m,
   7.6 mm for 4.5 m; the peaks come at 0.9–1.0 of it). After the peak the strength drops fast: the panels are
   brittle in this sense, as the DNV curves also say.

## 5. Checks

| Check | Result |
|---|---|
| Mesh (P1, bow to plate): 4 680 → 18 720 shells | 267.2 → 266.6 MPa (−0.2 %) |
| Peak clearly passed in every run | yes: all runs go to 1.9–3 × the yield shortening |
| DNV hand check | the four curves evaluated with the formulas read from the DNV pages; governing mode and $\sigma_{ET}$ in `results_panel/dnv_check.csv` |

## 6. What went wrong on the way

| Problem | Cause | Fix |
|---|---|---|
| First test stopped at once: "zero pivot", "overconstraint" | the ends were tied with a kinematic coupling of only the axial direction; this made extra internal nodes with no stiffness | one linear `*EQUATION` per end node instead: $u_1 - u_1^{RP} - (z - z_c)\,\theta_2^{RP} = 0$ |

## 7. Limits

- No welding residual stresses (they lower the strength of real panels by a few per cent more).
- Only compression along the stiffeners; no side pressure, no shear, no transverse load.
- Imperfections at the smallest DNV values and in one shape each; other shapes can be weaker.
- One steel (S355) and one stiffener spacing.

## 8. Files

| File | What it does |
|---|---|
| `stiffened_panel.py` | writes the 9 input files, runs them and reads the peak and the curve of each run |
| `dnv_panel_check.py` | the DNV-CG-0128 App. E hand check → `results_panel/dnv_check.csv` |
| `run_S22_TEST.bat`, `run_S22_A.bat`, `run_S22_B.bat`, `run_S22_ALL.bat` | run the jobs on Windows (2 chains × 2 cores) |
| `post/make_S22_charts.py` | draws the two charts in `figures/` |
| `make_pictures.py`, `run_pictures_S22.bat` | Abaqus/CAE without the window: pictures of the panels at the peak and after collapse from the `.odb` files (no new analysis) |

```
abaqus python stiffened_panel.py
python dnv_panel_check.py
python post/make_S22_charts.py
```

## 9. What AI did and what I did

The input generator, the DNV hand check, the run scripts and the charts were written with an AI assistant (Claude).
I chose the checks, ran every analysis and compared every number. The DNV formulas were read from the guideline
pages (not from memory) before they were coded.

## 10. References

1. DNV-CG-0128, *Buckling*, December 2023: Appendix E [3.3] (load–end shortening curves), Sec. 3 [3.3.4]
   (torsional buckling stress), Sec. 6 [5.4] (imperfection sizes).
2. IACS Common Structural Rules for bulk carriers and oil tankers (the same load–end shortening curves for hull
   girder ultimate strength).

The DNV documents are only cited; no text or figures from them are reproduced here.

*Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation.*
