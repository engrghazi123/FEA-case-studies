# Case 12b – Tube crushing with a top "trigger": do the folds start in the right place? (LS-DYNA)

**Status (4 Dec 2026): done.** A follow-up of [Case 12](../Case12_Tube_Crush/) (run S16).

**In one sentence:** with a larger starting imperfection near the pushed end, the folds now start at the top and stack
downwards, **as in the test photos**, and the peak force is within 4 % of the tests; but the mean crushing force hardly
changes (−5 % to +4 %), so the model stays 6–21 % below the tests: the fold position was not the cause of the gap.

## Why this run

The test photos (Park, Cho & Kim 2022, Fig. 27 and 28) show the first fold at the pushed top end. In the Case 12 model
(S9c: rounded corners and stronger cold-formed corners) the first fold formed near mid-height, because the starting
imperfection had the same size along the whole tube.

## What was changed

Only the starting imperfection: full size ($0.1\,\beta^2 t$, as before) in the half-wave next to the pushed end
(the top 90 mm), and a quarter of that size in the rest of the tube (my pick). Everything else is the S9c model.

## Results

| Tube | Test mean force (kN) | S9c (kN) | S16 trigger (kN) | S16 vs test | S16 vs S9c | Peak force S16 vs test (S9c) |
|---|---:|---:|---:|---:|---:|---:|
| US1 | 60.6 | 56.8 | 57.0 | −5.9 % | +0.4 % | −3.9 % (−14.4 %) |
| US2 | 101.0 | 87.5 | 86.6 | −14.3 % | −1.0 % | −2.0 % (−7.9 %) |
| US3 | 106.2 | 90.3 | 94.0 | −11.5 % | +4.0 % | −4.3 % (−8.0 %) |
| US4 | 271.6 | 226.3 | 215.4 | −20.7 % | −4.8 % | −1.9 % (−3.0 %) |
| US5 | 59.0 | 53.8 | 54.2 | −8.2 % | +0.7 % | +2.3 % (−2.9 %) |
| US6 | 148.4 | 135.2 | 131.0 | −11.7 % | −3.1 % | −2.3 % (−3.5 %) |

Tube US1 step by step – the folds now start at the top:

![US1 with the top trigger](figures/pic_S16_US1_stages.png)

Tube US4 – now folded in even rings from the top, as in the test photo (in S9c it folded only in its lower half):

![US4 with the top trigger](figures/pic_S16_US4_stages.png)

All 6 tubes after 295 mm:

![The 6 tubes with the top trigger](figures/pic_S16_folds_all.png)

## What it means

1. **The fold shape is now right**: the first fold at the pushed end, the next folds stacking downwards, even rings.
2. **The peak force is now right too**: within −4 % to +2 % of the tests (S9c: −15 % to −3 %). The first fold at the
   top end is what the tests show, and the peak follows.
3. **The mean force is not**: still 6–21 % below the tests, practically the same as S9c. So the place where the folds
   start does not explain the low mean force. What is left: the steel curve after the tensile strength (the model's
   curve is built only from the yield strength, tensile strength and uniform elongation; the folds strain the steel far
   beyond that), the real corner radius and the weld seam. US4, the thickest tube, stays the furthest off.
   **Follow-up (7 Dec):** [Case 12c](../Case12c_Tube_Crush_SteelCurve/) tested the steel curve: it changes the mean
   force by at most 1 %, so it is not the cause either.

## Checks

| Check | Result |
|---|---|
| Normal termination | all 6 runs (17–24 min each on 12 cores) |
| Kinetic / internal energy | below 0.1 % |
| Energy ratio | 0.999–1.000 |
| Contact (sliding) energy | −0.4 to −1.6 % of the internal energy |

## Files

| File | What it does |
|---|---|
| `tube_crush_k.py` | the Case 12 generator with the trigger (`jobs()`, `TRIGGER_REST = 0.25`) |
| `run_S16_ALL.bat`, `run_S16_A.bat`, `run_S16_B.bat`, `run_one.bat`, `find_lsdyna.bat` | run the jobs (2 chains x 12 cores) |
| `post/post_S16.py` | forces and energy checks from the `binout` files -> `results_S16/S16_results.csv` |
| `post/make_S16_pictures.py` | the pictures from the `d3plot` files (lasso-python + pyvista) |

Large files (`d3plot`, `binout`) are not stored in this repository.

## Reference

Y.I. Park, J.-S. Cho, J.-H. Kim (2022). Materials 15(6), 2107. https://doi.org/10.3390/ma15062107 (CC BY 4.0).
