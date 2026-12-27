# Case 18 – Dropped object on an offshore brace: denting in LS-DYNA vs. DNV-RP-C204

**Status (7 Dec 2026): done.** 14 runs on the server (S19), post-processing and charts on the laptop.

**In one sentence:** I dropped a rigid container bottom (a flat **box**) and a rigid **pipe** on a horizontal steel tube
of 1 m diameter in LS-DYNA and compared the dent with the DNV-RP-C204 denting curve. For a tube 4 D long the LS-DYNA
dent is **within −12 % to +6 %** of the DNV dent in all 12 runs; a longer tube (12 D) dents 9–29 % deeper.

![LS-DYNA dent against the DNV dent](figures/chart_S19_fe_vs_dnv.png)

---

## 1. Why this problem

Objects that fall from a crane – containers, pipes, tools – are a design case for offshore platforms. They hit braces
and deck legs and leave a dent. DNV-RP-C204 (Sec. 3.6) gives a curve for the force needed to dent a tube:

$$\frac{R}{R_c} = k\,c_1\left(\frac{w_d}{D}\right)^{c_2}, \qquad R_c = f_y\,\frac{t^2}{4}\sqrt{\frac{D}{t}}, \qquad
c_1 = 22 + 1.2\,\frac{B}{D}, \qquad c_2 = \frac{1.925}{3.5 + B/D}$$

($w_d$ = dent depth, $B$ = width of the contact along the tube, $k = 1$: no axial force in the tube). The energy taken
by the tube is the area under this curve, so the dent for a given drop energy $E$ is

$$w_d = D\left(\frac{E\,(c_2 + 1)}{R_c\,c_1\,D}\right)^{1/(c_2+1)}$$

[Case 13](../Case13_Monopile_Dent/) checked this curve for very large tubes (D = 10 m) and a flat plate. This case checks
it for a **brace-size tube** and for **two object shapes**.

## 2. The model (LS-DYNA R16.2, explicit, written by a Python script)

- **Tube:** D = 1000 mm, D/t 40 (t = 25 mm, $f_y$ = 345 MPa) and D/t 80 (t = 12.5 mm, $f_y$ = 355 MPa), S355 with
  $f_y$ by thickness (EN 10025-2), perfectly plastic as in Case 13, no strain rate.
- **Length** L = 4 D, both ends fully fixed (as Case 13 step 1); two extra runs with L = 12 D (a brace length).
- **Quarter model** (symmetry at y = 0 and at mid-length); forces and energies × 4 for the whole tube.
- Shells ELFORM 2, 5 points through the thickness, size $h = 0.172\sqrt{Rt}$ (19.2 mm and 13.6 mm):
  8 528 / 17 052 tube shells for 4 D, 25 584 / 51 156 for 12 D.
- **Objects (rigid, my picks):**
  - **BOX** – the flat bottom of a 10 t container, contact width B = 1.0 D along the tube (B/D = 1);
  - **PIPE** – a 5 t pipe of 0.5 m diameter falling **across** the tube: a line contact, so B/D = 0 in the DNV curve
    (my reading of the curve).
- **Energies:** 0.1 / 0.25 / 0.5 MJ for D/t 40 and 0.05 / 0.1 / 0.2 MJ for D/t 80 (drop heights 0.5–10 m).
  The object starts 5 mm above the tube with the speed $v_0 = \sqrt{2E/m}$; gravity is left out (it adds less than
  1 % of the energy during the short impact).
- Contact object–tube: automatic surface to surface, friction 0.1.

**What is measured:**

- dent = how far the object moves into the tube: $|u_x|$ of the object − $|u_x|$ of the back of the tube − 5 mm gap
  (load against indentation, as the DNV curve);
- permanent dent = top of the tube minus back of the tube, after the object has bounced off;
- force = 4 × contact force.

## 3. Results

| Run | Drop height | DNV dent | LS-DYNA dent | LS-DYNA / DNV | Permanent dent | Peak force |
|---|---:|---:|---:|---:|---:|---:|
| D/t 40, box, 0.1 MJ | 1.0 m | 60 mm | 54.6 mm | 0.91 | 37.8 mm | 2.58 MN |
| D/t 40, box, 0.25 MJ | 2.6 m | 114 mm | 105.9 mm | 0.93 | 108.6 mm | 3.77 MN |
| D/t 40, box, 0.5 MJ | 5.1 m | 186 mm | 166.9 mm | 0.90 | 175.8 mm | 5.03 MN |
| D/t 40, pipe, 0.1 MJ | 2.0 m | 82 mm | 86.8 mm | 1.06 | 70.3 mm | 2.08 MN |
| D/t 40, pipe, 0.25 MJ | 5.1 m | 148 mm | 146.2 mm | 0.99 | 124.7 mm | 3.03 MN |
| D/t 40, pipe, 0.5 MJ | 10.2 m | 231 mm | 218.1 mm | 0.94 | 200.2 mm | 3.93 MN |
| D/t 80, box, 0.05 MJ | 0.5 m | 75 mm | 74.9 mm | 1.00 | 65.3 mm | 1.09 MN |
| D/t 80, box, 0.1 MJ | 1.0 m | 122 mm | 114.1 mm | 0.94 | 103.9 mm | 1.50 MN |
| D/t 80, box, 0.2 MJ | 2.0 m | 198 mm | 174.6 mm | 0.88 | 174.9 mm | 1.96 MN |
| D/t 80, pipe, 0.05 MJ | 1.0 m | 100 mm | 106.0 mm | 1.06 | 78.6 mm | 0.90 MN |
| D/t 80, pipe, 0.1 MJ | 2.0 m | 157 mm | 154.0 mm | 0.98 | 128.0 mm | 1.20 MN |
| D/t 80, pipe, 0.2 MJ | 4.1 m | 246 mm | 225.9 mm | 0.92 | 203.2 mm | 1.65 MN |
| **12 D long:** D/t 40, pipe, 0.25 MJ | 5.1 m | 148 mm | 160.6 mm | **1.09** | 118.7 mm | 2.61 MN |
| **12 D long:** D/t 80, pipe, 0.1 MJ | 2.0 m | 157 mm | 202.9 mm | **1.29** | 140.3 mm | 0.98 MN |

**What this shows:**

1. **For a short tube the DNV curve is good.** The 12 runs with L = 4 D are within −12 % to +6 % of DNV.
2. **The box dents a little less than DNV says** (−12 % to 0 %). Its force rises faster than the DNV curve at larger
   dents (chart below), because the flat bottom presses the tube wall flat over its whole width.
3. **The pipe with B/D = 0 fits well** (−8 % to +6 %): my reading of a line contact as B/D = 0 is supported by these runs.
4. **A longer tube dents deeper:** +9 % (D/t 40) and +29 % (D/t 80) for 12 D instead of 4 D, with the same energy.
   This is the same lesson as the Case 13 length study: the fixed ends 2 D from the dent make a short tube stiffer.
   For a real brace the distance to the joints matters.
5. **The tube springs back.** 5–20 % of the energy is elastic and goes back into the object (it bounces at 1.3–4.0 m/s);
   the permanent dent of the tube wall is up to about 35 % smaller than its largest dent for the smallest energies.

![Force against dent](figures/chart_S19_force_dent.png)

**What the dent looks like** (LS-DYNA, tube D/t 80, 0.2 MJ, at the output frame nearest to the deepest dent; the
quarter model is mirrored to the whole tube; colour = plastic strain; the object is see-through blue):

| Container bottom (box): dent 175 mm | Falling pipe: dent 226 mm |
|---|---|
| ![Box](figures/pic_S19_DT80_box_0p2MJ.png) | ![Pipe](figures/pic_S19_DT80_pipe_0p2MJ.png) |

The box flattens the top of the tube over its whole width; the pipe makes a narrow, deeper dent across the tube. Both
spread plastic strain in an X shape towards the fixed ends.

Video of both impacts side by side: [`figures/video_dropped_objects.mp4`](figures/video_dropped_objects.mp4) (14 s).

## 4. Checks

| Check | Result |
|---|---|
| All 14 runs | normal termination |
| Energy ratio (total / initial) at the end | 1.000 in 12 runs, 1.005 and 1.017 in two |
| Hourglass / internal energy at the end | at most 0.2 % |
| Energy taken by the tube at the largest dent | 99.4–99.8 % of the drop energy (4 × internal energy of the tube) |
| Two ways to measure the dent | for the pipe the object and the top of the tube agree within 5 mm; under the flat box the top of the tube moves up to 35 mm further than the box (the centre of the wall lifts off the box), so the object displacement is used |
| End time long enough | end time = 10 × DNV dent / impact speed; the largest dent comes at 0.02–0.05 s, the runs end at 0.13–0.31 s |

## 5. What went wrong on the way

| Problem | Cause | Fix |
|---|---|---|
| First run on the server: "item 1 of line is too long" | the output interval 0.000186001 was written with 11 characters; LS-DYNA allows at most 10 per number on a card | every number now goes through `fmt()`, which shortens it to 10 characters; all cards checked before the files go to the server |
| Dent at the end of the run looked negative | the object moves away after the bounce, so object minus tube is no longer a dent | the permanent dent is taken from the top and the back of the tube |

## 6. Limits

- Rigid objects: a real container bottom or pipe also deforms and takes part of the energy (see Case 17 for a ship bow).
- Impact at mid-length, straight down, no axial force in the tube ($k = 1$).
- No strain rate (Case 13c: about 2–4 % smaller dents with strain rate).

## 7. Files

| File | What it does |
|---|---|
| `dropped_object_k.py` | writes the 14 input files |
| `run_S19_A.bat`, `run_S19_B.bat`, `run_S19_ALL.bat`, `run_one.bat`, `find_lsdyna.bat` | run the jobs on Windows (12 cores per job) |
| `collect_S19_results.bat`, `collect_S19_d3plot.bat` | copy only the result files from the server |
| `post/post_S19.py` | reads the `binout` files; writes `results_S19/S19_results.csv` and one history file per run |
| `post/make_S19_charts.py` | draws the two charts in `figures/` |
| `post/make_S19_pictures.py`, `post/dyna_pics.py` | pictures straight from the `d3plot` files (lasso-python + pyvista, no LS-PrePost); colour = plastic strain |

```
python post/post_S19.py
python post/make_S19_charts.py
```

Large files (`d3plot`, `binout`) are not stored in this repository.

## 8. What AI did and what I did

The input generator, the run scripts, the post-processing and the charts were written with an AI assistant (Claude).
I chose the checks, ran every analysis on the servers and compared every number.

## 9. References

1. DNV-RP-C204, *Design against accidental loads*, October 2010, Sec. 3.6 (denting of tubular members) and Sec. 4 (dropped objects).
2. EN 10025-2, *Hot rolled products of structural steels – Part 2* (yield stress by thickness).
3. Case 13 of this repository (the same method for D = 10 m tubes).

The DNV documents are only cited; no text or figures from them are reproduced here.

*Author: Amer Riaz Ghazi – mechanical engineer, PhD researcher in nonlinear finite element simulation.*
