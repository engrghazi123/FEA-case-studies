# Case 29 – Thermal ratcheting in ANSYS: when does a hot pressure tube keep growing?

**Question.** A tube has constant pressure. Its inside and outside get different temperatures again and again. When does the tube become a little larger with every cycle?

**Answer in one line.** ANSYS and a separate Python program put all 90 tubes on the same side of the limit. A closed tube can take about 23 % more than the classic Bree diagram says, for pressure up to half of yield.

![Growth map](figures/1_growth_map.png)

Video, three tubes over 30 cycles: [`figures/video_ratcheting.mp4`](figures/video_ratcheting.mp4) (12 s).

Self-learning work with Ansys Student 2027 R1.

## 1. Model

| Item | Value |
|---|---|
| Tube | radius 100 mm, wall 1 mm, closed ends |
| Material | E = 200 GPa, ν = 0.3, yield stress 250 MPa, thermal expansion 1.2e-5 1/°C, **no hardening** (chosen values) |
| Load | constant pressure; then the temperature difference through the wall is switched on and off 30 times |
| X | hoop stress from pressure / yield stress: 0.1 to 1.0 |
| Y | elastic thermal stress / yield stress: 0.5 to 5 |
| Elements | PLANE183, axisymmetric. 90 short tube slices with their own X and Y in **one** ANSYS model |

## 2. What happens

![Growth over the cycles](figures/2_growth_cycles.png)

- Below the limit the tube grows a little in the first cycle and then stops.
- Above the limit it grows by the same amount in every cycle and never stops. This is called ratcheting.
- For X = 0.6 and Y = 4.0 the diameter grows by 6.5 % in 30 cycles, although the stress from pressure alone is only 60 % of yield.

## 3. Classic limit and closed tube

The classic Bree diagram (1967) [1] looks only at the hoop stress. A closed tube also has an axial stress, and with the von Mises rule the limit moves.

| X | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 | 1.0 |
|---|---|---|---|---|---|---|---|---|---|
| Classic limit Y | 5.00 | 3.33 | 2.50 | 2.00 | 1.60 | 1.20 | 0.80 | 0.40 | 0 |
| Closed tube, Python program | 6.15 | 4.09 | 3.07 | 2.45 | 2.03 | 1.68 | 1.33 | 0.94 | 0.59 |

The classic limit is on the safe side here. Similar work on two stress directions: Bree (1989) [2], Ng and Nadarajah (1996) [3].

## 4. Checks

| Check | Result |
|---|---|
| Python program with hoop stress only | gives the classic Bree limits |
| ANSYS against the Python closed tube | same behaviour in all 90 tubes: 43 grow, 47 stop |
| Growth per cycle | ANSYS is typically 1.6 % higher; more right next to the limit (33 against 25 millionths at X = 0.5, Y = 2.5) |

**Limits of this study.** No hardening, no creep, no change of the material with temperature, and the equations are for small movements. Real steels harden, so real growth is often smaller. Growth of many percent only shows the trend. This is not a design check.

## 5. Files

| File | What it is |
|---|---|
| `make_bree_files.py` | writes the ANSYS input files |
| `bree_check.py`, `own_grid.py`, `boundary.py` | the Python program, its 90 tubes and its limit line |
| `post_bree.py`, `compare.py`, `make_figures.py` | read the ANSYS tables, comparison, charts and video |
| `results_ansys/` | growth of all 90 tubes after every half cycle, and the comparison table |

## 6. How I worked

The scripts, the Python check and the charts were made with an AI assistant (Claude). The ANSYS jobs ran on my computer: I started the run window, and the assistant prepared the jobs and read the results.

## References

1. J. Bree, *Elastic-plastic behaviour of thin tubes subjected to internal pressure and intermittent high-heat fluxes*, Journal of Strain Analysis, 1967
2. J. Bree, International Journal of Mechanical Sciences, 1989: https://doi.org/10.1016/0020-7403(89)90030-1
3. H. W. Ng, C. Nadarajah, Journal of Pressure Vessel Technology, 1996: https://doi.org/10.1115/1.2842174
