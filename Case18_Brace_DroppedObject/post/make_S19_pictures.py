"""Case 18 (S19) - pictures straight from the LS-DYNA d3plot files (no LS-PrePost needed):
  pic_S19_DT80_box_0p2MJ.png    tube D/t 80 hit by the container bottom (0.2 MJ), at the deepest dent
  pic_S19_DT80_pipe_0p2MJ.png   the same tube hit by the falling pipe (0.2 MJ), at the deepest dent
The models are quarter models: they are mirrored to the whole tube. The object (rigid) is see-through blue.
Run from the case folder:   python post/make_S19_pictures.py   (numpy, matplotlib, lasso-python, pyvista)"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dyna_pics as dp

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(CASE, 'runs')
FIG = os.path.join(CASE, 'figures')


def picture(job, fname, cam, size=(1800, 1100), vmax=0.10):
    h = np.genfromtxt(os.path.join(CASE, 'results_S19', job + '_history.csv'), delimiter=',', names=True)
    t = h['time_s'][int(np.argmax(h['dent_obj_mm']))]
    d = dp.load_state(os.path.join(RUNS, job), job, time=t)
    X, idx, pe, pidx, tl = dp.shells(d)
    obj = dp.part_mask(pidx, tl, 'rigid object')
    X0 = d.arrays[dp.A.node_coordinates]
    zmid = X0[:, 2].max()
    disp = lambda P: np.c_[P[:, 2] - zmid, P[:, 1], P[:, 0]] / 1000.0      # along the tube, sideways, up (m)
    tube = dp.mirror4(X, idx, ~obj, pe, zmid, disp)
    ob = dp.mirror4(X, idx, obj, None, zmid, disp)
    print(job, 'state at %.4f s (deepest dent %.0f mm at %.4f s)' % (d.arrays[dp.A.global_timesteps][-1],
                                                                       h['dent_obj_mm'].max(), t))
    dp.render(os.path.join(FIG, fname), tube, ob, cam, vmax, size, opacity=0.35)


if __name__ == '__main__':
    os.makedirs(FIG, exist_ok=True)
    CAM = [(-2.6, -3.6, 1.35), (0.0, 0.0, 0.05), (0.0, 0.0, 1.0)]     # a little from above: the dent is seen in the outline
    picture('DO_DT80_BOX_0p2MJ', 'pic_S19_DT80_box_0p2MJ.png', CAM)
    picture('DO_DT80_PIPE_0p2MJ', 'pic_S19_DT80_pipe_0p2MJ.png', CAM)
