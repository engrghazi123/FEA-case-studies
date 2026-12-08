"""Case 12c (S17) - pictures straight from the LS-DYNA d3plot files (no LS-PrePost needed):
  pic_S17_folds_S16_vs_S17.png   tubes US1 and US4 after 235 mm of crushing: flat steel curve after the tensile
                                 strength (Case 12b, S16) next to the curve that keeps hardening (Case 12c, S17)
Colour = effective plastic strain (largest value through the thickness); grey = no plastic strain. Full tubes; the rigid
plate is not drawn. Run from the case folder:   python post/make_S17_pictures.py
Needs numpy, matplotlib, lasso-python, pyvista; the Case 12b runs are read from ../Case12b_Tube_Crush_Trigger/runs."""
import os
import sys

import numpy as np
import pyvista as pv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dyna_pics as dp

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS_17 = os.path.join(CASE, 'runs')
RUNS_16 = os.path.join(os.path.dirname(CASE), 'Case12b_Tube_Crush_Trigger', 'runs')
FIG = os.path.join(CASE, 'figures')
CRUSH = 235.0            # mm: US1 and US2 of S17 were stopped at 237 and 248 mm
H0 = 450.0               # tube length (mm), as Case 12
VMAX = 0.5


def at_crush(run_dir, job, dx):
    d = dp.D3plot(os.path.join(run_dir, job, 'd3plot'), state_array_filter=[
        dp.A.node_displacement, dp.A.global_timesteps, dp.A.element_shell_effective_plastic_strain])
    X = d.arrays[dp.A.node_displacement]
    crush = H0 - X[:, :, 2].max(axis=1)
    s = int(np.argmin(np.abs(crush - CRUSH)))
    P = X[s].copy()
    P[:, 0] += dx
    idx = d.arrays[dp.A.element_shell_node_indexes]
    m = dp.poly(P, idx, d.arrays[dp.A.element_shell_effective_plastic_strain][s].max(axis=1))
    print(job, run_dir[-30:], 'state %d, crush %.0f mm' % (s, crush[s]))
    return m.rotate_z(30.0, point=(dx, 0.0, 0.0)), crush[s]


if __name__ == '__main__':
    os.makedirs(FIG, exist_ok=True)
    ms, labs = [], []
    for i, (run_dir, job, lab) in enumerate([(RUNS_16, 'US1_HD_R2CT', 'US1, flat\n(Case 12b)'),
                                             (RUNS_17, 'US1_HX_R2CT', 'US1, hardening\n(Case 12c)'),
                                             (RUNS_16, 'US4_HD_R2CT', 'US4, flat\n(Case 12b)'),
                                             (RUNS_17, 'US4_HX_R2CT', 'US4, hardening\n(Case 12c)')]):
        m, c = at_crush(run_dir, job, 230.0 * i + (60.0 if i >= 2 else 0.0))
        ms.append(m)
        labs.append(lab)
    label_z = 260.0
    b = np.array([m.bounds for m in ms])
    x0, x1 = b[:, 0].min(), b[:, 1].max()
    fc = (0.5 * (x0 + x1), 0.0, 0.5 * label_z - 10.0)
    cam = [(fc[0], -1500.0, fc[2] + 550.0), fc, (0.0, 0.0, 1.0)]
    dp.render(os.path.join(FIG, 'pic_S17_folds_S16_vs_S17.png'), ms, None, cam, VMAX, (2200, 1100),
              labels=([(m.center[0], 0.0, label_z) for m in ms], labs), parallel=True,
              scale=0.5 * max(1.3 * (label_z + 40.0), 1.08 * (x1 - x0 + 120.0) / 2.0))
