"""Case 13b (S14) - pictures straight from the LS-DYNA d3plot files (no LS-PrePost needed):
  pic_S14_M4_11MJ.png   D/t 160 tube 4 D long, elements h/4, when the dent has taken 11 MJ (the design energy)
Quarter models (symmetry y = 0 and z = L/2), mirrored to the whole tube. The rigid plate (ship) is see-through blue.
Run from the case folder:   python post/make_S14_pictures.py   (numpy, matplotlib, lasso-python, pyvista)"""
import os
import re
import sys

import numpy as np
from lasso.dyna import Binout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dyna_pics as dp

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(CASE, 'runs')
FIG = os.path.join(CASE, 'figures')
GAP = 10.0
E_SHIP = 11.0e9


def dent_curve(job):
    h = open(os.path.join(RUNS, job, job + '.k')).read(1500)
    plate, back = map(int, re.search(r'plate node (\d+), back node (\d+)', h).groups())
    b = Binout(os.path.join(RUNS, job, 'binout*'))
    t = np.array(b.read('nodout', 'time'))
    ids = list(b.read('nodout', 'ids'))
    ux = np.array(b.read('nodout', 'x_displacement'))
    dent = -ux[:, ids.index(plate)] + ux[:, ids.index(back)] - GAP
    F = np.abs(np.array(b.read('rcforc', 'x_force')))
    F = np.interp(t, np.array(b.read('rcforc', 'time')), (F[:, 0] if F.ndim > 1 else F) * 4)
    W = np.concatenate([[0.0], np.cumsum(0.5 * (F[1:] + F[:-1]) * np.diff(dent))])
    return t, dent, W


def picture(job, fname, when, cam, window=25.0, vmax=0.10):
    t, dent, W = dent_curve(job)
    tt = np.interp(E_SHIP, W, t) if when == '11MJ' else None
    d = dp.load_state(os.path.join(RUNS, job), job, time=tt, last=(when == 'end'))
    ts = d.arrays[dp.A.global_timesteps][-1]
    X, idx, pe, pidx, tl = dp.shells(d)
    plate = dp.part_mask(pidx, tl, 'rigid plate')
    X0 = d.arrays[dp.A.node_coordinates]
    zmid = X0[:, 2].max()
    near = np.abs(X0[idx].mean(axis=1)[:, 2] - zmid) <= window * 1000.0
    disp = lambda P: np.c_[P[:, 2] - zmid, P[:, 1], P[:, 0]] / 1000.0      # along the tube, sideways, up (m)
    tube = dp.mirror4(X, idx, ~plate & near, pe, zmid, disp)
    pl = dp.mirror4(X, idx, plate, None, zmid, disp)
    print(job, when, 'state at %.3f s, dent %.0f mm, energy %.1f MJ' % (ts, np.interp(ts, t, dent), np.interp(ts, t, W) / 1e9))
    dp.render(os.path.join(FIG, fname), tube, pl, cam, vmax, (1800, 1100))


if __name__ == '__main__':
    os.makedirs(FIG, exist_ok=True)
    CAM = [(-22.0, -27.0, 14.0), (0.0, 0.0, 1.5), (0.0, 0.0, 1.0)]       # a little from above: the dent is seen in the outline
    picture('DT160_B0p5_M4', 'pic_S14_M4_11MJ.png', '11MJ', CAM)
