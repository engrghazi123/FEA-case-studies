# Case 12c – Tube crushing in LS-DYNA: effect of the steel curve after the tensile strength

**Status (7 Dec 2026): done, with 4 of the 6 tubes.** A follow-up of [Case 12](../Case12_Tube_Crush/) and
[Case 12b](../Case12b_Tube_Crush_Trigger/) (run S17).

**In one sentence:** I let the steel keep hardening after its tensile strength (in Case 12b the curve was flat there).
The mean crushing force **hardly changes (−0.2 % to +1.0 %)**, so the model stays 6–18 % below the tests. The steel
curve at large strains is **not** the reason for the gap.

![Force against plate travel, S16 and S17](figures/chart_S17_force_crush.png)

## Why this run

Case 12b got the fold shape and the peak force right, but the mean crushing force stayed 6–21 % below the tests
(Park, Cho & Kim 2022). One suspect was the steel curve. The model's true stress–strain curve was built only from the
yield strength, the tensile strength and the strain at the tensile strength, and it was **flat** after the true tensile
strength (true plastic strain about 0.16–0.19). In the folds the steel strains much further: in the US4 tube 47 % of
the output points end above that strain, and 11 % above 0.5. Real steel keeps hardening there.

## What was changed

Only the steel curve after the true tensile strength ("HX"). It now rises with a power law (Hollomon):

$$\sigma = \sigma_{u,\text{true}}\left(\frac{\varepsilon_p}{\varepsilon_{p,u}}\right)^{n}, \qquad n = \ln(1 + e_u)$$

up to a plastic strain of 2 ($\sigma_{u,\text{true}}$ = true tensile strength, $\varepsilon_{p,u}$ = its plastic strain,
$e_u$ = engineering strain at the tensile strength). For US4, for example, the stress at a plastic strain of 0.5 is
642 MPa instead of 533 MPa (+20 %), and at 1.0 it is 722 MPa (+35 %). The stronger corner zone gets the same curve
(never below its own yield). Everything else is the Case 12b model: rounded corners 2 t, stronger cold-formed corners,
top trigger imperfection, ELFORM 16 shells, 5 mm mesh.

## What happened to the runs

| Tube | Run | Crushing reached |
|---|---|---|
| US3, US4 | normal termination, 29 min each | 295 mm (full run) |
| US1, US2 | stopped by me at 240 / 252 mm | 237 / 248 mm in the saved result files |
| US5, US6 | not run | – |

At 14:35 another user's job started on the shared server and took about 90 % of the processors; US1 and US2 then ran
about 400 times slower. Their result files were saved at 237 and 248 mm of crushing. So that every tube is compared
in the same way, **the mean force is taken up to 235 mm** for all runs, for S16 (Case 12b) as well.

## Results

Mean crushing force up to 235 mm (kN):

| Tube | Test | S16 (curve flat) | S17 (curve rising) | S17 vs S16 | S17 vs test |
|---|---:|---:|---:|---:|---:|
| US1 (100 × 2.2) | 60.6 | 57.2 | 57.1 | −0.2 % | −5.8 % |
| US2 (100 × 2.8) | 101.0 | 88.1 | 88.1 | 0.0 % | −12.8 % |
| US3 (100 × 3.0) | 106.2 | 94.9 | 95.9 | +1.0 % | −9.7 % |
| US4 (100 × 4.2) | 271.6 | 222.4 | 223.2 | +0.4 % | −17.8 % |

Up to 295 mm (US3 and US4 only, as in Case 12b): US3 96.0 kN (−9.6 % vs test, S16 94.0), US4 217.9 kN (−19.8 %,
S16 215.4). The peak force is the same as in S16 (−4.3 % to −1.9 % vs the tests): the peak comes before the steel
reaches its tensile strength.

## What it means

1. **The steel curve after the tensile strength is not the cause of the low mean force.** Making the steel 20–35 %
   stronger at large strains changes the mean force by at most 1 % (the internal energy at the end of the run is about
   3 % higher in US3 and US4).
2. Why so little? The force curves show the folds forming at slightly different moments with the harder steel, so it
   seems to change the fold shape a little rather than simply raise the force. I have not checked this further.
3. **What is left to explain the 6–18 % gap:** the real wall thickness and corner radius of the test tubes (the paper
   gives only nominal sizes), the weld seam, and how the test mean force was taken (the paper does not give the crush
   length). These need data from the test tubes, not another model change, so this series stops here.

![US1 and US4 after 235 mm](figures/pic_S17_folds_S16_vs_S17.png)
*Tubes US1 and US4 after 235 mm of crushing: flat steel curve after the tensile strength (Case 12b) next to the curve
that keeps hardening (Case 12c). The folds are the same; only the colours (plastic strain, 0 to 0.5) differ a little.*

Video of tube US3 being crushed by 295 mm, with the force: [`figures/video_tube_crushing.mp4`](figures/video_tube_crushing.mp4) (17 s).

## Checks

| Check | Result |
|---|---|
| Steel curve read correctly | `d3hsp` echoes the 8 points (e.g. US4: 366.8, 533.3, 589.4, 642.2 … 810.7 MPa) |
| Kinetic / internal energy | below 0.1 % |
| Energy ratio | 0.999–1.000 |
| Hourglass energy | 0 % (ELFORM 16) |

## Files

| File | What it does |
|---|---|
| `tube_crush_k.py` | the Case 12b generator with the "HX" steel curve (`hx_points()`, `jobs()`) |
| `run_S17_ALL.bat`, `run_S17_A.bat`, `run_S17_B.bat`, `run_one.bat`, `find_lsdyna.bat` | run the jobs (2 chains x 12 cores) |
| `collect_S17_results.bat`, `collect_S17_d3plot.bat` | copy only the result files from the server |
| `post/post_S17.py` | mean and peak forces from the `binout` files (also reads the Case 12b runs) -> `results_S17/S17_results.csv` |
| `post/make_S17_charts.py` | draws `figures/chart_S17_force_crush.png` |
| `post/make_S17_pictures.py`, `post/dyna_pics.py` | pictures straight from the `d3plot` files (lasso-python + pyvista, no LS-PrePost); colour = plastic strain |

```
python post/post_S17.py
python post/make_S17_charts.py
```

Large files (`d3plot`, `binout`) are not stored in this repository.

## What AI did and what I did

The input generator, the run scripts, the post-processing and the chart were written with an AI assistant (Claude).
I chose the checks, ran every analysis on the servers and compared every number.

## Reference

Y.I. Park, J.-S. Cho, J.-H. Kim (2022). *Numerical and Experimental Investigation of Quasi-Static Crushing Behaviors of
Steel Tubular Structures.* Materials 15(6), 2107. https://doi.org/10.3390/ma15062107 (CC BY 4.0).

*Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation.*
