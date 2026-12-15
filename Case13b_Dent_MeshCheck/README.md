# Case 13b – Ship impact on a monopile in LS-DYNA: mesh convergence of the dent

**Status (7 Dec 2026): done.** 4 runs on the server (S14), post-processing and chart on the laptop.

**In one sentence:** I ran four of the [Case 13](../Case13_Monopile_Dent/) dent models again with elements half (h / 2)
and a quarter (h / 4) of the Case 13 size. The design result, **the dent from 11 MJ, changes by only 0.2–0.3 %**, and
the force changes by at most 4 % up to a dent of 0.15 D. Only far past the design dent (0.09 D and more) does the
finest mesh find a sudden inward snap of the wall that the coarser meshes do not show.

![Force against dent for three meshes](figures/chart_S14_force_dent.png)

---

## 1. Why this problem

Case 13 compared LS-DYNA dents with the DNV-RP-C204 denting curve. All its runs used square shell elements of size

$$h = 0.172\,\sqrt{R\,t}$$

(96 mm for D/t 160). A reviewer will ask: *is the dent the same with a finer mesh?* If it is not, the Case 13
comparison with DNV says more about the mesh than about the tube.

## 2. The model

The same input generator as Case 13 (`monopile_dent_k.py`): quarter model of a tube D = 10 m, S355 perfectly plastic,
rigid flat plate B = 0.5 D pushed in at constant speed, shells ELFORM 2 with 5 points through the thickness.
Only the element size changes:

| Job | D/t | Tube length | Element size | Case 13 run used as the base |
|---|---:|---:|---|---|
| DT160_B0p5_M2 | 160 | 4 D | h / 2 = 48.1 mm | DT160_B0p5 |
| DT160_B0p5_M4 | 160 | 4 D | h / 4 = 24.0 mm | DT160_B0p5 |
| DT160_B0p5_L16_M2 | 160 | 16 D | h / 2 = 48.1 mm | DT160_B0p5_L16 |
| DT240_B0p5_L16_M2 | 240 | 16 D | h / 2 = 39.3 mm | DT240_B0p5_L16 |

The 11 MJ dent is the dent where the area under the force–dent curve reaches 11 MJ (the design bow impact of Case 13).

## 3. Results

Force from LS-DYNA (MN) at four dent depths, normal mesh against the finer mesh:

| Job | at 0.05 D | at 0.10 D | at 0.15 D | at 0.20 D |
|---|---|---|---|---|
| D/t 160, 4 D, h / 2 | 18.91 → 18.55 (−1.9 %) | 39.48 → 39.08 (−1.0 %) | 55.20 → 56.32 (+2.0 %) | 72.45 → 49.79 (−31 %) |
| D/t 160, 4 D, h / 4 | 18.91 → 18.41 (−2.6 %) | 39.48 → 14.28 (−64 %) | 55.20 → 7.65 (−86 %) | 72.45 → 10.92 (−85 %) |

For the two 16 D tubes (h / 2) the force stays within ±0.8 % (D/t 160) and within 1.4 % (D/t 240; −3.9 % at 0.05 D)
of the normal mesh.

**The design result** – the dent from 11 MJ:

| Tube | Normal mesh | Finer mesh | Change | DNV-RP-C204 |
|---|---:|---:|---:|---:|
| D/t 160, 4 D, h / 2 | 731 mm | 733 mm | +0.2 % | 649 mm |
| D/t 160, 4 D, h / 4 | 731 mm | 733 mm | +0.3 % | 649 mm |
| D/t 160, 16 D, h / 2 | 1192 mm | 1195 mm | +0.3 % | 649 mm |
| D/t 240, 16 D, h / 2 | 1912 mm | 1917 mm | +0.2 % | 979 mm |

So the Case 13 conclusions (a short tube is close to DNV, a long tube dents much deeper) do not depend on the mesh.

![Finest mesh at 11 MJ](figures/pic_S14_M4_11MJ.png)
*Finest mesh (elements h/4), D/t 160, at the output frame nearest to 11 MJ (11.4 MJ, dent 747 mm); quarter model
mirrored to the whole tube; colour = plastic strain; the rigid plate is see-through blue.*

## 4. The snap of the finest mesh

With h / 4 the force falls suddenly from about 32 MN to 11 MN at a dent of about 0.09 D (time 0.43–0.51 s). In the same
moment the wall under the plate runs ahead of the plate by 170–350 mm: the flattened wall **snaps inward** (it buckles
through). With h / 2 a smaller drop (about 57 → 47 MN) comes later, at about 0.16 D; the normal mesh shows no drop up to 0.24 D.

Why I do not trust it yet:

- the hourglass energy of the h / 4 run is **8 %** of the internal energy (all other runs: below 0.5 %);
- the kinetic energy is 9 % of the internal energy during the snap (a dynamic event, not a slow push);
- a snap that appears earlier each time the mesh gets finer can be real (a finer mesh can follow a short buckle) or
  numerical (reduced-integration shells with hourglass modes).

The way to decide is the same h / 4 run with fully integrated shells (ELFORM 16, no hourglass modes). This does not
change the design result: the 11 MJ dent (0.073 D) comes **before** the snap in every mesh.

**Follow-up S14b (8 Dec, ELFORM 16 = fully integrated shells, no hourglass modes):**

| Run | Dent at 11 MJ | Force at 0.05 D | Force at 0.10 D | Force at 0.15 D | Force at 0.20 D | Hourglass / internal energy |
|---|---:|---:|---:|---:|---:|---:|
| Case 13 (h, ELFORM 2) | 731 mm | 18.9 MN | 39.5 MN | 55.2 MN | 72.5 MN | – |
| h / 2, ELFORM 2 (S14) | 733 mm | 18.6 MN | 39.1 MN | 56.3 MN | 49.8 MN | 0.1 % |
| **h / 2, ELFORM 16 (S14b)** | **720 mm** | 19.1 MN | 40.1 MN | 55.9 MN | 56.1 MN | 0 |
| h / 4, ELFORM 2 (S14) | 733 mm | 18.4 MN | 14.3 MN | 7.7 MN | 10.9 MN | 8 % |
| h / 4, ELFORM 16 (S14b) | not reached | 19.0 MN | – | – | – | 0 |

- **h / 2 with ELFORM 16** gives the design dent within 1.5 % of Case 13 (720 against 731 mm), with no hourglass
  energy at all. The design result does not depend on the element formulation.
- **h / 4 with ELFORM 16 did not finish:** the server's MPI connection broke at t = 0.28 s, when the dent was 572 mm
  (0.057 D), before the design dent and before the snap (0.09 D). Up to there it follows the other meshes (19.0 MN at
  0.05 D). So the snap of the h / 4 ELFORM 2 run is **still an open point**; it would need the h / 4 ELFORM 16 run to
  be restarted (about 9.5 h on 12 cores).
- Results: `results_S14/S14b_EF16_check.csv` (`post/post_S14b.py`).

## 5. Checks

| Check | Result |
|---|---|
| All 4 runs | normal termination |
| Hourglass / internal energy at the end | 0.12 % (h / 2, 4 D), 0.19 % and 0.48 % (16 D), **8.0 %** (h / 4) |
| Kinetic / internal energy for dents above 0.1 D | 1.6 % (h / 2, 4 D), 8.6 % and 17 % (16 D, as in Case 13), 9.3 % (h / 4) |
| Same post-processing as Case 13 | the base values are read from the Case 13 table `results_S10c/S10c_length_study.csv` |

## 6. What went wrong on the way

Nothing in these runs. The snap of the h / 4 run is an open point (Section 4), not an error.

## 7. Files

| File | What it does |
|---|---|
| `monopile_dent_k.py` | the Case 13 input generator, with the element size as a parameter |
| `make_jobs_S14.py` | writes the 4 input files of this case |
| `run_S14_A.bat`, `run_S14_B.bat`, `run_S14_ALL.bat`, `run_one.bat`, `find_lsdyna.bat` | run the jobs on Windows (12 cores per job) |
| `post/post_S14.py` | reads the `binout` files and writes `results_S14/S14_mesh_check.csv` |
| `post/make_S14_charts.py` | draws `figures/chart_S14_force_dent.png` (needs the Case 13 `binout` files for the normal mesh) |
| `post/make_S14_pictures.py`, `post/dyna_pics.py` | pictures straight from the `d3plot` files (lasso-python + pyvista, no LS-PrePost); colour = plastic strain |

```
python post/post_S14.py
python post/make_S14_charts.py
```

Large files (`d3plot`, `binout`) are not stored in this repository.

## 8. What AI did and what I did

The input generator, the run scripts, the post-processing and the chart were written with an AI assistant (Claude).
I chose the checks, ran every analysis on the servers and compared every number.

## 9. References

1. DNV-RP-C204, *Design against accidental loads*, October 2010, Sec. 3.6 (denting of tubular members).
2. Case 13 of this repository (model, method and the normal-mesh results).

The DNV documents are only cited; no text or figures from them are reproduced here.

*Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation.*
