"""Case 17 (S18) - pictures straight from the LS-DYNA d3plot files (no LS-PrePost needed):
  pic_S18_rigid_11MJ.png   rigid bow, 11 MJ, at the deepest dent of the monopile
  pic_S18_soft_11MJ.png    soft (crumpling) bow, 11 MJ, at the deepest dent
  pic_S18_soft_25MJ.png    soft bow, 24.75 MJ, at the largest bow crush: the bow takes most of the energy
Close-up of the monopile around the impact height (+-12 m); colour = effective plastic strain (largest value through the
thickness), on the monopile and on the steel bow; grey = no plastic strain. Rigid parts (rigid bow, bulkhead at the back
of the bow) are see-through blue. Each state is read alone (the d3plot has one file per state).
Run from the case folder:   python post/make_S18_pictures.py   (numpy, matplotlib, lasso-python, pyvista)"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dyna_pics as dp

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(CASE, 'runs')
FIG = os.path.join(CASE, 'figures')
ZWIN = 12000.0


def picture(job, fname, cam, vmax=0.10, when='dent'):
    h = np.genfromtxt(os.path.join(CASE, 'results_S18', job + '_history.csv'), delimiter=',', names=True)
    t = h['time_s'][int(np.argmax(h['dent_mm' if when == 'dent' else 'bow_crush_mm']))]
    d = dp.load_state(os.path.join(RUNS, job), job, time=t)
    X, idx, pe, pidx, tl = dp.shells(d)
    rigid = dp.part_mask(pidx, tl, 'rigid')
    bow = dp.part_mask(pidx, tl, 'bow') & ~rigid
    X0 = d.arrays[dp.A.node_coordinates]
    zc = X0[idx[rigid | bow]].mean(axis=(0, 1))[2]                 # impact height
    near = np.abs(X0[idx].mean(axis=1)[:, 2] - zc) <= ZWIN
    P = (X - np.array([0.0, 0.0, zc])) / 1000.0
    mono = ~rigid & ~bow & near
    deform = [dp.poly(P, idx[mono], pe[mono])]
    if bow.any():
        deform.append(dp.poly(P, idx[bow], pe[bow]))
    solid = dp.poly(P, idx[rigid])
    i = int(np.argmin(np.abs(h['time_s'] - d.arrays[dp.A.global_timesteps][-1])))
    print(job, 'state at %.2f s (asked for %.2f s); at the state: dent %.0f mm, bow crush %.0f mm'
          % (d.arrays[dp.A.global_timesteps][-1], t, h['dent_mm'][i], h['bow_crush_mm'][i]))
    dp.render(os.path.join(FIG, fname), deform, solid, cam, vmax, (1800, 1200), opacity=0.25)


if __name__ == '__main__':
    os.makedirs(FIG, exist_ok=True)
    CAM = [(14.0, -24.0, 20.0), (2.5, 0.0, 0.0), (0.0, 0.0, 1.0)]       # from the side and above: dent and bow folds
    picture('BOW_RIGID_11MJ', 'pic_S18_rigid_11MJ.png', CAM)
    picture('BOW_SOFT_11MJ', 'pic_S18_soft_11MJ.png', CAM)
    picture('BOW_SOFT_25MJ', 'pic_S18_soft_25MJ.png', CAM, when='crush')
