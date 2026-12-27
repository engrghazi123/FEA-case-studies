# Case 26 – Gear tooth contact in ANSYS: contact pressure, load sharing and tip relief

**Question.** What happens to the contact pressure and the root stress when the load passes from one tooth to the next? And what does tip relief change?

**Answer in one line.** Without tip relief the tooth tips press with a sharp corner, and the contact pressure there is more than twice the Hertz value.
A tip relief of 40 µm removes these peaks and lets the gears turn more evenly, but the root stress becomes 5 to 6 % higher.

![Stress at the tooth tip](figures/5_tip_contact_stress.png)

Video, the teeth rolling through each other: [`figures/video_gear_contact.mp4`](figures/video_gear_contact.mp4) (15 s).

Self-learning work with Ansys Student 2027 R1.

## 1. Model

| Item | Value |
|---|---|
| Gears | FZG type C test gears: module 4.5 mm, 16 and 24 teeth, centre distance 91.5 mm, face width 14 mm, profile shift 0.1817 / 0.1715 [1] |
| Tooth root | cut by a rack tool with a tip radius of 0.38 × module; tip edges with 0.2 mm radius (**assumed**) |
| Tip relief | none, as in the real gears [1]; second set with 40 µm at both tips, parabolic, over the last 5.8 mm of roll length (**assumed**) |
| Material | steel, elastic: E = 210 GPa, ν = 0.3 |
| Elements | 2D, plane strain, 6-node triangles (PLANE183); contact elements CONTA172 / TARGE169, no friction |
| Element size at the contact | 0.04 mm (0.02 mm in the fine mesh) |
| Load | torque on the pinion, 35.3 to 239.3 Nm (test load stages K3 to K8 [1]); the wheel is held |
| Positions | 33 for each gear set, from before the first to after the last contact of one tooth pair, solved one after the other |

The turning is very slow (static). Dynamic loads are not included.

## 2. Contact pressure

![Contact pressure](figures/1_contact_pressure.png)

- Where one tooth pair carries the whole load, ANSYS gives the Hertz pressure (about 1450 to 1550 MPa).
- Without relief, the bent teeth touch too early and too late, and the tip corner digs into the other tooth: 3587 and 3655 MPa.
- **These two peak values are not final.** With elements of half the size the first one becomes 4988 MPa. A sharp corner has no fixed pressure in an elastic model.
  The real corner would wear or yield. The message is where it happens, not the exact number.
- With relief the highest pressure is 1667 MPa, and it rises and falls smoothly.

![Load stages](figures/4_load_stages.png)

At the pitch point the six torques give 0.9 to 3.6 % less than the Hertz formula (0.9 % at the highest torque). At low torque the contact is only a few elements wide.

## 3. Root stress

![Root stress](figures/2_root_stress.png)

| 239 Nm | Pinion | Wheel |
|---|---|---|
| ANSYS, load at the pitch point | 276 MPa | 260 MPa |
| Hand formula, same load point | 275 MPa | 265 MPa |
| ANSYS, highest value, no relief | 300 MPa | 289 MPa |
| ANSYS, highest value, tip relief | 318 MPa | 304 MPa |
| Hand formula, load at the outer end of single contact | 332 MPa | 321 MPa |

- The hand formula has the form of ISO 6336-3 (as printed in IACS UR M56 [2]), without load factors.
- It is on the safe side here, by about 11 %. The teeth bend, so the second pair already helps a little before the theoretical point.
- With relief the second pair helps later. The root stress then comes closer to the formula.

## 4. Load sharing and even turning

![Load share](figures/3_load_share.png)

- Without relief a pair takes about 40 % of the load almost at once. With relief the load grows slowly from zero.
- The lag of the wheel changes by 12 µm without relief and by 4 µm with relief. This change (transmission error) is a known cause of gear noise.
- The relief is chosen for this torque. At another torque the best value is different.

## 5. Checks

| Check | Result |
|---|---|
| Hertz formula against published values for this gear type [1] | same within rounding (570 to 1490 MPa) |
| Finer mesh, five positions | Hertz zone 1476 → 1491 MPa (Hertz 1488), root stress within 0.4 %, load share within 0.01; only the corner peak changes a lot |
| Own finite element code in Python, same meshes, no ANSYS | root stress within about 1 % and load share within 0.01 at positions with a settled contact; up to 6 % and 0.03 where a pair is just starting or ending |
| Balance | contact force along the line of action = torque / base radius, within 1 % at every position |
| Contact settings | the ANSYS default contact stiffness gave 3 to 8 % too low pressure; the runs use a stiffer contact (FKN = 5, penetration limit 0.1 µm) |

**Limits of this study.** 2D and elastic: no crowning, no misalignment, no friction, no lubricant film, no dynamic load. Stress below the surface was not studied. Not a full ISO 6336 check.

## 6. Files

| File | What it is |
|---|---|
| `gear_mesh.py`, `make_run_files.py` | exact tooth shape, mesh (needs gmsh, numpy) and the ANSYS input files |
| `run_L29_AUTO.bat` | runs the ANSYS jobs whose names are in `GO.txt` |
| `post_ansys.py`, `post_table.py` | read the ANSYS tables and write `results_summary.csv` |
| `results_ansys/results_summary.csv` | pressure, load share, root stress and lag for all 77 solved positions |
| `hand_formulas.py`, `make_figures.py` | Hertz and root stress formulas, charts 1 to 4 |
| `make_pictures.py` | picture 5 and the video; it needs the large ANSYS tables, which are not stored here |
| `python_check/` | the own finite element code and its results |

## 7. How I worked

The scripts, the mesh, the Python check and the charts were made with an AI assistant (Claude). The ANSYS jobs ran on my computer: I started the run window, and the assistant prepared the jobs and read the results.

## References

1. *Torque loss characterization of an FZG-C Type C-GF gear rebuilt via Direct Laser Deposition*, Research Square preprint rs-8428757 (gear data, load stages, Hertz pressures): https://www.researchsquare.com/article/rs-8428757/v1
2. IACS UR M56 Rev.4 Corr.2, *Marine gears – load capacity of involute parallel axis spur and helical gears*
