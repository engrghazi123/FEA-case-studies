# Case 17 – Ship impact on the IEA 15 MW monopile in LS-DYNA: deformable bow and shared energy (DNV-RP-C204)

**Status (7 Dec 2026): done.** 5 runs on the server (S18), post-processing and charts on the laptop.

**In one sentence:** In [Case 13](../Case13_Monopile_Dent/) the ship was rigid, so all the impact energy went into the
monopile. Here the ship has a steel bow that can crumple. A **soft** bow takes **47 % (11 MJ) to 69 % (25 MJ)** of the
energy, and the monopile dent is **25 % smaller** at 11 MJ (against the rigid bow) and **49 % smaller** at 24.75 MJ
(against the strong bow). A **strong** bow hardly crumples and acts as a rigid one.

![Dent and energy split](figures/chart_S18_dent_energy.png)

---

## 1. Why this problem

DNV-RP-C204 describes three ways to design for a ship collision: the ship is strong and the structure takes all the
energy (strength design), the structure is strong and the ship takes it (ductility design of the ship), or both take a
share (**shared-energy design**). Case 13 used the first, safe, assumption: a rigid ship. This case asks how much the
bow of the ship takes in reality, and how much smaller the dent then becomes.

## 2. The model (LS-DYNA R16.2, explicit, written by a Python script)

**Monopile:** exactly the Case 13 step 2 model: the IEA 15 MW reference monopile from −30 m to +15 m, full shell model,
S355 perfectly plastic, seabed fixed, a stiff flange, tower beams and the rotor-nacelle mass on top.

**Ship:** a supply vessel of 5000 t + 10 % added mass (bow impact, DNV-OS-A101), at 2 m/s (**11 MJ**) and 3 m/s
(**24.75 MJ**), as in Case 13.

**Bow (my own simplification, not a real ship drawing):**

- a blunt wedge: flat stem 1 m wide, sides at 35° to the ship axis, 6 m long, 5 m high (= 0.5 D, as the Case 13 plate), 3 decks;
- steel plates only; the stiffeners are "smeared" into the plate thickness:
  - **SOFT:** side 12 mm, stem 15 mm, decks 10 mm;
  - **STRONG:** side 20 mm, stem 25 mm, decks 15 mm;
- ship steel NV-36 ($f_y$ = 355 MPa, $f_u$ = 490 MPa), true stress–strain curve with a Hollomon law after the linear
  part (as Case 12c), no fracture;
- behind the bow a rigid bulkhead carries the rest of the ship mass and moves only along the ship axis;
- **RIGID:** the same wedge, all rigid, as the reference;
- contacts bow–monopile (friction 0.1) and bow with itself (the folds);
- mass scaling only on the small stem elements; the added mass is 3–5 t, below 0.1 % of the ship mass.

**What is measured:**

- dent = $|u_x|$ of the monopile front node − $|u_x|$ of the back node, at the impact height;
- bow crush = $|u_x|$ of the bulkhead − $|u_x|$ of the stem;
- energy split = internal energy of the monopile parts and of the bow parts (LS-DYNA `matsum`).

## 3. Results

| Run | Largest dent | Dent at the end | Bow crush | Peak force | Energy in the bow | DNV dent | Case 13 (rigid flat plate) |
|---|---:|---:|---:|---:|---:|---:|---:|
| RIGID, 11 MJ | 1460 mm | 1342 mm | 0 | 13.6 MN | 0 % | 937 mm | 1006 mm |
| STRONG, 11 MJ | 1457 mm | 1340 mm | 1 mm | 13.6 MN | 0.3 % | 937 mm | 1006 mm |
| SOFT, 11 MJ | 1091 mm | 997 mm | 514 mm | 10.4 MN | 46.7 % | 937 mm | 1006 mm |
| STRONG, 24.75 MJ | 2271 mm | 2077 mm | 3 mm | 20.7 MN | 0.6 % | 1620 mm | 1486 mm |
| SOFT, 24.75 MJ | 1164 mm | 1080 mm | 2599 mm | 10.9 MN | 69.2 % | 1620 mm | 1486 mm |

**What this shows:**

1. **The strong bow acts as a rigid one.** Its plates hardly deform (bow crush 1–3 mm); the dent is the same as with the rigid wedge.
2. **The soft bow caps the force.** It crumples at about 10–11 MN. The monopile cannot be pushed harder than that, so
   its dent stops at about 1.1 m, whatever the energy. At 24.75 MJ the bow crushes 2.6 m of its 6 m length and takes
   69 % of the energy; the dent (1164 mm) is half of the strong-bow dent (2271 mm).
3. **All bows follow the same force–dent curve of the monopile** (chart below). The bow does not change how stiff the
   monopile is; it only decides where the monopile stops on that curve.
4. **The narrow stem dents more than a flat plate.** The rigid wedge (stem 1 m wide) gives 1460 mm at 11 MJ, about
   1.45 × the Case 13 flat plate (5 m wide, 1006 mm), and 1.56 × the DNV dent (937 mm, which uses the same width
   0.5 D as the plate). A narrow contact makes a deeper, more local dent.

![Force against dent](figures/chart_S18_force_dent.png)

**Shared-energy design in numbers:** with this soft bow the rigid-ship assumption overestimates the dent by 34 %
(11 MJ: 1460 against 1091 mm, rigid against soft). For a real design, the bow force must come from the real ship, not
from my simplified bow.

**What the impact looks like** (LS-DYNA, the monopile ±12 m around the impact height; colour = plastic strain, largest
value through the thickness; rigid parts see-through blue):

| Rigid bow, 11 MJ: deepest dent 1460 mm | Soft bow, 11 MJ: deepest dent 1091 mm |
|---|---|
| ![Rigid bow](figures/pic_S18_rigid_11MJ.png) | ![Soft bow](figures/pic_S18_soft_11MJ.png) |

![Soft bow, 24.75 MJ](figures/pic_S18_soft_25MJ.png)
*Soft bow, 24.75 MJ, at the end of the impact: the bow has crumpled by 2.6 m and taken 69 % of the energy; the
monopile keeps a dent of 1.08 m.*

Video, rigid bow next to soft bow at 24.75 MJ: [`figures/video_strong_vs_soft_bow.mp4`](figures/video_strong_vs_soft_bow.mp4) (16 s).

## 4. Checks

| Check | Result |
|---|---|
| All 5 runs | normal termination |
| Energy ratio (total / initial) at the end | 1.000 in four runs, 1.017 in STRONG 24.75 MJ |
| Hourglass / internal energy at the end | at most 1.4 % (SOFT bows), below 0.3 % in the others |
| Added mass from mass scaling | 3.2 t (SOFT) and 5.2 t (STRONG), below 0.1 % of the 5500 t ship |
| SOFT 24.75 MJ: did the ship stop? | at the end of the run (2.0 s) 0.83 MJ of the 24.76 MJ kinetic energy is left (3 %); the dent had its largest value at 0.53 s |
| RIGID against STRONG | the same dent within 3 mm: the bow model does not add flexibility by itself |

## 5. What went wrong on the way

| Problem | Cause | Fix |
|---|---|---|
| Post-processing stopped on the RIGID run | the rigid run has no mass scaling, so the `added_mass` array in `glstat` is empty | the script now writes 0 for an empty array |

## 6. Limits

- The bow is my own simplified wedge with smeared stiffeners and no fracture. A real bow has frames, stringers and a
  bulb; its crushing force can be higher or lower.
- No strain rate (Case 13c showed that it makes the monopile dent only 2–4 % smaller; for the bow steel it would raise
  the crushing force).
- One impact height and a head-on impact only.

## 7. Files

| File | What it does |
|---|---|
| `bow_impact_k.py` | writes the 5 input files (monopile as Case 13 step 2, plus the bow) |
| `run_S18_A.bat`, `run_S18_B.bat`, `run_S18_ALL.bat`, `run_one.bat`, `find_lsdyna.bat` | run the jobs on Windows (12 cores per job) |
| `collect_S18_results.bat`, `collect_S18_d3plot.bat` | copy only the result files from the server |
| `post/post_S18.py` | reads the `binout` files; writes `results_S18/S18_results.csv` and one history file per run |
| `post/make_S18_charts.py` | draws the two charts in `figures/` |
| `post/make_S18_pictures.py`, `post/dyna_pics.py` | pictures straight from the `d3plot` files (lasso-python + pyvista, no LS-PrePost); colour = plastic strain |

```
python post/post_S18.py
python post/make_S18_charts.py
```

Large files (`d3plot`, `binout`) are not stored in this repository.

## 8. What AI did and what I did

The input generator, the run scripts, the post-processing and the charts were written with an AI assistant (Claude).
I chose the checks, ran every analysis on the servers and compared every number.

## 9. References

1. DNV-RP-C204, *Design against accidental loads*, October 2010 (Sec. 3: ship collision, shared-energy design, denting of tubes).
2. DNV-OS-A101, *Safety principles and arrangements*, July 2026, Sec. [4.3] (ship collision energies).
3. E. Gaertner et al. (2020). *Definition of the IEA Wind 15-Megawatt Offshore Reference Wind Turbine.* NREL/TP-5000-75698.
4. Case 13 (rigid ship, same monopile) and Case 12c (steel curve) of this repository.

The DNV documents are only cited; no text or figures from them are reproduced here.

*Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation.*
