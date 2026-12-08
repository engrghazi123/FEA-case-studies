"""Case 10b (S11) - pictures straight from the LS-DYNA d3plot files (no LS-PrePost needed):
  pic_S11_DT160_end.png   the three D/t 160 tubes (perfect, class A dent, class C dent) at the end of the push (70 mm)
  pic_S11_DT240_end.png   the same for D/t 240
Colour = effective plastic strain (largest value through the thickness); grey = no plastic strain. Full tubes, the tube
axis is vertical. Run from the case folder:   python post/make_S11_pictures.py
Needs numpy, matplotlib, lasso-python, pyvista."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dyna_pics as dp

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(CASE, 'runs')
FIG = os.path.join(CASE, 'figures')
NAMES = [('GMNA', 'perfect tube'), ('A', 'class A dent'), ('C', 'class C dent')]


def row(dt, vmax=0.05):
    ms, labs = [], []
    for i, (kind, lab) in enumerate(NAMES):
        job = 'DT%03d_%s_AX' % (dt, kind)
        d = dp.load_state(os.path.join(RUNS, job), job, last=True)
        X, idx, pe, pidx, tl = dp.shells(d)
        P = np.c_[X[:, 0], X[:, 2], X[:, 1]] / 1000.0 + np.array([14.0 * i, 0.0, 0.0])   # tube axis up (m)
        ms.append(dp.poly(P, idx, pe))
        labs.append(lab)
        print(job, 'state at %.3f s, largest plastic strain %.3f' % (d.arrays[dp.A.global_timesteps][-1], pe.max()))
    label_z = 22.5
    fc = (14.0, 0.0, 10.0)
    cam = [(fc[0], -60.0, 22.0), fc, (0.0, 0.0, 1.0)]
    dp.render(os.path.join(FIG, 'pic_S11_DT%03d_end.png' % dt), ms, None, cam, vmax, (2200, 1200),
              labels=([(m.center[0], 0.0, label_z) for m in ms], labs), parallel=True, scale=15.0)


if __name__ == '__main__':
    os.makedirs(FIG, exist_ok=True)
    row(160)
    row(240)
