# Case 27 – Spinning rotor in ANSYS: whirl speeds, critical speeds and unbalance

**Question.** At which speeds does a rotor on two bearings start to shake? And is a simple beam model good enough, compared with a 3D solid model?

**Answer in one line.** The beam model gives the published critical speeds within 1 %. The 3D solid model gives 1 to 7 % lower whirl speeds, because the sharp steps in the shaft are softer than beams assume.

![Whirl speeds and critical speeds](figures/1_campbell.png)

Video, the first two whirl shapes: [`figures/video_rotor_whirl.mp4`](figures/video_rotor_whirl.mp4) (12 s).

Self-learning work with Ansys Student 2027 R1.

## 1. Model

| Item | Value |
|---|---|
| Rotor | stepped steel shaft, 355 mm long, 18 pieces, from Nelson and McVaugh (1976) [1], data as listed in the ANSYS Verification Manual, case VM254 [2] |
| Disk | point mass 1.401 kg with rotary inertia, 89 mm from the left end (not drawn in the pictures) |
| Bearings | two, linear springs. Set A: with cross stiffness (35.03 and −8.756 MN/m). Set B: equal in all directions (43.78 MN/m) |
| Material | E = 207.8 GPa, density 7806 kg/m³, ν = 0.3 (**assumed**) |
| Beam model | BEAM188 with shear, 57 nodes |
| 3D solid model | SOLID186 bricks, 72,571 nodes; disk and bearings tied to the average movement of the cross-section |
| Spin speed | 0 to 100,000 rpm, gyroscopic effect on |
| Unbalance | 10 g·mm at the disk and 1000 N·s/m damping in each bearing (**both assumed**) |

Remark: VM254 prints the hole sizes under "inner diameter". With 30.4, 35.6 and 30.4 mm as diameters my results fit the published ones, and these values are used here.

## 2. Critical speeds

A critical speed is a spin speed that is equal to a natural whirl speed. A small unbalance then moves the rotor a lot.

| Critical speed, equal bearings (set B) | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Paper [1], [2] (rpm) | 15,470 | 17,159 | 46,612 | 49,983 | 64,752 |
| ANSYS beams (rpm) | 15,367 | 16,994 | 46,496 | 49,801 | 64,269 |
| Difference | −0.7 % | −1.0 % | −0.2 % | −0.4 % | −0.7 % |

With cross stiffness (set A, in the chart) the ANSYS critical speeds are 13,830, 16,380, 39,830, 48,110 and 59,300 rpm.

## 3. Beams against the 3D solid model

| Solid / beam, whirl speeds 1 to 5 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| no spin | 0.979 | 0.972 | 0.993 | 0.989 | 0.946 |
| 100,000 rpm | 0.934 | 0.992 | 0.984 | 0.970 | 0.946 |

- I first checked if this difference is an error. A plain shaft without steps, with the same disk and bearings, gives the same whirl speeds with beams and with solids (within 0.1 % for the first two, 0.4 % for all five).
- So the difference comes from the steps. Beams assume that a thick collar is fully stiff from its first millimetre. In 3D the outer corner of a short collar carries little.
- Using 60 instead of 20 modes in the solid solution changes the whirl speeds by less than 0.1 %, and a coarser mesh by 0.3 % or less.

## 4. Unbalance

![Unbalance response](figures/2_unbalance.png)

- The disk moves 230 µm at 16,400 rpm. At 30,000 rpm it moves only about 6 µm.
- With cross stiffness the unbalance also excites the backward whirl (13,830 rpm). With equal bearings it would not.
- The height of the peaks depends on the assumed damping. The speeds hardly do.

![Whirl shapes](figures/3_whirl_shapes.png)

## 5. Checks

| Check | Result |
|---|---|
| Published critical speeds | within 1.0 % |
| Own rotor program in Python (beams with shear) | whirl speeds within 0.05 %, unbalance movement within 1 % |
| Plain shaft, beams against solids | see section 3 |

**Limits of this study.** Linear springs for the bearings (a real oil film changes with speed), no shaft damping, no casing. The finer solid mesh did not run (a badly shaped element), so the mesh check of the solid model uses a coarser mesh.

## 6. Files

| File | What it is |
|---|---|
| `make_rotor_files.py`, `make_check_files.py`, `make_shape_file.py` | write the ANSYS input files |
| `rotor_check.py` | the own rotor program |
| `post_rotor.py`, `make_figures.py` | read the ANSYS results, charts and video (the ANSYS output files are not stored here) |
| `results_ansys/` | whirl speeds, unbalance movement, whirl shapes |

## 7. How I worked

The scripts, the Python check and the charts were made with an AI assistant (Claude). The ANSYS jobs ran on my computer: I started the run window, and the assistant prepared the jobs and read the results.

## References

1. H. D. Nelson, J. M. McVaugh, *The dynamics of rotor-bearing systems using finite elements*, Journal of Engineering for Industry, 1976
2. ANSYS Verification Manual, VM254: https://ansyshelp.ansys.com/public/Views/Secured/corp/v271/en/ans_vm/Hlp_V_VM254.html
