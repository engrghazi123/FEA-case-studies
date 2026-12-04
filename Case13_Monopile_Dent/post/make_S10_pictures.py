"""Case 13 - pictures straight from the LS-DYNA d3plot files (no LS-PrePost needed).

  pic_S10_dent_4D_11MJ.png      step 1, tube 4 D long (D/t 160), when 11 MJ has been absorbed
  pic_S10_dent_16D_11MJ.png     length study, tube 16 D long (D/t 160), when 11 MJ has been absorbed
  pic_S10_step2_whole_11MJ.png  step 2, IEA 15 MW monopile, bow impact 11 MJ, at the deepest dent
  pic_S10_step2_dent_11MJ.png   the same, close-up of the dent

Run from the case folder:   python post/make_S10_pictures.py
Needs: numpy, matplotlib, lasso-python, pyvista (pip install pyvista). Colour = effective plastic strain
(largest value through the thickness); grey = no plastic strain. The rigid plate (ship) is see-through blue.

Step 1 models are quarter models: they are mirrored to the full tube. The picture state is the d3plot state
closest to the time when the work on the dent reaches 11 MJ (read from the binout files).
Step 2 writes every state into its own file (d3plotNN = time (NN - 1) x 0.05 s): the script copies the base
file d3plot and the state file of the deepest dent into a temporary folder and reads only that state.
"""
import os
import re
import shutil
import tempfile

import matplotlib
import numpy as np
import pyvista as pv
from lasso.dyna import Binout, D3plot, ArrayType as A
from matplotlib.colors import ListedColormap

pv.OFF_SCREEN = True
CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.environ.get('CASE13_RUNS', os.path.join(CASE, 'runs'))
FIG = os.environ.get('CASE13_FIG', os.path.join(CASE, 'figures'))
GAP = 10.0
E_SHIP = 11.0e9
_base = matplotlib.colormaps['YlOrRd'](np.linspace(0.15, 1, 240))
CMAP = ListedColormap(np.vstack([np.tile([0.78, 0.80, 0.83, 1.0], (16, 1)), _base]))   # grey band = elastic
BAR = dict(title='Plastic strain (-)', vertical=False, position_x=0.30, position_y=0.04, width=0.4, height=0.06,
           color='black', fmt='%.2f', n_labels=5, title_font_size=26, label_font_size=22)


def dent_curve(job, factor):
    h = open(os.path.join(RUNS, job, job + '.k')).read(1500)
    plate, back = map(int, re.search(r'plate node (\d+), back node (\d+)', h).groups())
    b = Binout(os.path.join(RUNS, job, 'binout*'))
    t = np.array(b.read('nodout', 'time'))
    ids = list(b.read('nodout', 'ids'))
    ux = np.array(b.read('nodout', 'x_displacement'))
    dent = -ux[:, ids.index(plate)] + ux[:, ids.index(back)] - GAP
    F = np.abs(np.array(b.read('rcforc', 'x_force')))
    F = np.interp(t, np.array(b.read('rcforc', 'time')), (F[:, 0] if F.ndim > 1 else F) * factor)
    W = np.concatenate([[0.0], np.cumsum(0.5 * (F[1:] + F[:-1]) * np.diff(dent))])
    return t, dent, W


def parts(d, state):
    X = d.arrays[A.node_displacement][state]          # lasso: current node positions
    idx = d.arrays[A.element_shell_node_indexes]
    pe = d.arrays[A.element_shell_effective_plastic_strain][state].max(axis=1)
    titles = [str(x) for x in d.arrays[A.part_titles]]
    plate = np.isin(d.arrays[A.element_shell_part_indexes], [i for i, x in enumerate(titles) if 'rigid plate' in x.lower()])
    return X, idx, pe, plate


def poly(P, quads, cell=None):
    m = pv.PolyData(P, np.hstack([np.full((len(quads), 1), 4), quads]).ravel())
    if cell is not None:
        m.cell_data['pe'] = cell
    return m


def render(fname, tube, plate, cam, vmax, size, opacity=0.3, bar=None):
    bar = dict(BAR, n_labels=int(round(vmax / 0.02)) + 1, **(bar or {}))
    p = pv.Plotter(off_screen=True, window_size=size)
    p.set_background('white')
    p.add_mesh(tube, scalars='pe', cmap=CMAP, clim=(0, vmax), smooth_shading=True, specular=0.25,
               show_scalar_bar=True, scalar_bar_args=bar)
    p.add_mesh(plate, color='#3f6fd1', opacity=opacity)
    p.camera_position = cam
    out = os.path.join(FIG, fname)
    p.screenshot(out)
    p.close()
    print('written', out)


def step1(job, fname, cam, window=25.0):
    """Quarter model mirrored to the full tube. Display axes (m): along the tube, sideways, up (= push direction)."""
    t, dent, W = dent_curve(job, 4)
    t11 = np.interp(E_SHIP, W, t)
    d = D3plot(os.path.join(RUNS, job, 'd3plot'), state_array_filter=[A.node_displacement, A.global_timesteps,
                                                                       A.element_shell_effective_plastic_strain])
    s = int(np.argmin(np.abs(d.arrays[A.global_timesteps] - t11)))
    print(job, 'state %d at %.3f s (11 MJ at %.3f s, dent %.0f mm)' % (s, d.arrays[A.global_timesteps][s], t11,
                                                                       np.interp(t11, t, dent)))
    X, idx, pe, plate = parts(d, s)
    X0 = d.arrays[A.node_coordinates]
    zmid = X0[:, 2].max()
    near = np.abs(X0[idx].mean(axis=1)[:, 2] - zmid) <= window * 1000.0
    tube_blocks, plate_blocks = [], []
    for sy in (1, -1):
        for sz in (1, -1):
            P = X.copy()
            P[:, 1] *= sy
            P[:, 2] = zmid + sz * (P[:, 2] - zmid)
            Q = np.c_[P[:, 2] - zmid, P[:, 1], P[:, 0]] / 1000.0
            flip = (lambda q: q) if sy * sz > 0 else (lambda q: q[:, ::-1])   # one mirror turns the faces round
            sel = ~plate & near
            tube_blocks.append(poly(Q, flip(idx[sel]), pe[sel]))
            plate_blocks.append(poly(Q, flip(idx[plate])))
    tube = tube_blocks[0].merge(tube_blocks[1:])
    plt_ = plate_blocks[0].merge(plate_blocks[1:])
    render(fname, tube, plt_, cam, vmax=0.08, size=(1800, 1100))


def step2(job, names, cams):
    t, dent, _ = dent_curve(job, 1)
    t_max = t[int(np.argmax(dent))]
    k = int(round(t_max / 0.05)) + 1
    tmp = tempfile.mkdtemp()
    try:
        shutil.copy(os.path.join(RUNS, job, 'd3plot'), os.path.join(tmp, 'd3plot'))
        shutil.copy(os.path.join(RUNS, job, 'd3plot%02d' % k), os.path.join(tmp, 'd3plot01'))
        d = D3plot(os.path.join(tmp, 'd3plot'), state_array_filter=[A.node_displacement, A.global_timesteps,
                                                                     A.element_shell_effective_plastic_strain])
        print(job, 'deepest dent %.0f mm at %.2f s -> file d3plot%02d, state time %.3f s'
              % (dent.max(), t_max, k, d.arrays[A.global_timesteps][-1]))
        X, idx, pe, plate = parts(d, -1)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    P = X / 1000.0
    pl = poly(P, idx[plate])
    for name, (cam, zwin, size, bar) in zip(names, cams):
        sel = ~plate
        if zwin:
            sel &= np.abs(d.arrays[A.node_coordinates][idx].mean(axis=1)[:, 2]) <= zwin * 1000.0
        render(name, poly(P, idx[sel], pe[sel]), pl, cam, vmax=0.10, size=size, opacity=0.25, bar=bar)


if __name__ == '__main__':
    # camera = (position, focal point, view-up), in m
    CAM1 = [(-13.0, -15.0, 16.0), (1.0, 0.0, 3.0), (0.0, 0.0, 1.0)]
    step1('DT160_B0p5', 'pic_S10_dent_4D_11MJ.png', CAM1)
    step1('DT160_B0p5_L16', 'pic_S10_dent_16D_11MJ.png', CAM1)
    step2('IMP_BOW_11MJ', ('pic_S10_step2_whole_11MJ.png', 'pic_S10_step2_dent_11MJ.png'),
          (([(95.0, -50.0, -7.5), (0.0, 0.0, -7.5), (0.0, 0.0, 1.0)], None, (1100, 1500),
            dict(vertical=True, position_x=0.80, position_y=0.25, width=0.06, height=0.5)),
           ([(30.0, -14.0, 0.0), (5.0, 0.0, 0.0), (0.0, 0.0, 1.0)], 12.0, (1800, 1200), None)))
