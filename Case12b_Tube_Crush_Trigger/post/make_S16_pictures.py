"""Case 12b (S16, top-trigger imperfection) - pictures of the crushed tubes straight from the LS-DYNA d3plot files (no LS-PrePost needed).

  pic_S16_folds_all.png     the 6 tubes of S16 (S9c model + top trigger imperfection) after 295 mm of crushing
  pic_S16_US1_stages.png    tube US1 at 0, 74, 147, 221 and 295 mm of crushing
  pic_S16_US4_stages.png    tube US4 at the same stages

Run from the case folder:   python post/make_S9_pictures.py
Needs: numpy, lasso-python, pyvista (pip install pyvista). Colour = effective plastic strain (largest value through
the thickness); grey = no plastic strain. The models are full tubes; the rigid plate is not drawn.
"""
import os

import matplotlib
import numpy as np
import pyvista as pv
from lasso.dyna import D3plot, ArrayType as A
from matplotlib.colors import ListedColormap

pv.OFF_SCREEN = True
CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.environ.get('CASE12_RUNS', os.path.join(CASE, 'runs'))
FIG = os.environ.get('CASE12_FIG', os.path.join(CASE, 'figures'))
TUBES = {'US1': '100 x 2.2', 'US2': '100 x 2.8', 'US3': '100 x 3.0',
         'US4': '100 x 4.2', 'US5': '75 x 2.1', 'US6': '75 x 3.2'}
VMAX = 0.5
_base = matplotlib.colormaps['YlOrRd'](np.linspace(0.15, 1, 240))
CMAP = ListedColormap(np.vstack([np.tile([0.78, 0.80, 0.83, 1.0], (6, 1)), _base]))   # grey = elastic
BAR = dict(title='Plastic strain (-)', vertical=False, position_x=0.30, position_y=0.04, width=0.4, height=0.05,
           color='black', fmt='%.1f', n_labels=6, title_font_size=24, label_font_size=20)


def load(job):
    return D3plot(os.path.join(RUNS, job, 'd3plot'), state_array_filter=[
        A.node_displacement, A.global_timesteps, A.element_shell_effective_plastic_strain])


def mesh(d, state, dx=0.0):
    X = d.arrays[A.node_displacement][state].copy()
    X[:, 0] += dx
    idx = d.arrays[A.element_shell_node_indexes]
    m = pv.PolyData(X, np.hstack([np.full((len(idx), 1), 4), idx]).ravel())
    m.cell_data['pe'] = d.arrays[A.element_shell_effective_plastic_strain][state].max(axis=1)
    return m.rotate_z(30.0, point=(dx, 0.0, 0.0))        # turn each tube so that two sides are seen


def scene(fname, meshes, labels, size, label_z=480.0):
    """Row of tubes seen from the front and a little from above; parallel projection, framed to fit."""
    p = pv.Plotter(off_screen=True, window_size=size)
    p.set_background('white')
    for i, m in enumerate(meshes):
        p.add_mesh(m, scalars='pe', cmap=CMAP, clim=(0, VMAX), smooth_shading=True, specular=0.3,
                   show_scalar_bar=(i == 0), scalar_bar_args=BAR)
    pts = [(m.center[0], 0.0, label_z) for m in meshes]
    p.add_point_labels(pts, labels, font_size=24, text_color='black', shape=None, show_points=False,
                       always_visible=True, justification_horizontal='center')
    b = np.array([m.bounds for m in meshes])
    x0, x1 = b[:, 0].min(), b[:, 1].max()
    z0, z1 = 0.0, label_z + 40.0
    fc = (0.5 * (x0 + x1), 0.0, 0.5 * (z0 + z1) - 0.06 * (z1 - z0))
    p.camera_position = [(fc[0], fc[1] - 1500.0, fc[2] + 550.0), fc, (0.0, 0.0, 1.0)]
    p.enable_parallel_projection()
    aspect = size[0] / size[1]
    p.camera.parallel_scale = 0.5 * max(1.25 * (z1 - z0), 1.08 * (x1 - x0 + 120.0) / aspect)
    out = os.path.join(FIG, fname)
    p.screenshot(out)
    p.close()
    print('written', out)


def all_tubes():
    ms, labs = [], []
    for i, (s, size) in enumerate(TUBES.items()):
        d = load(s + '_HD_R2CT')
        ms.append(mesh(d, -1, dx=230.0 * i))
        labs.append('%s\n%s mm' % (s, size))
    scene('pic_S16_folds_all.png', ms, labs, (2400, 1000), label_z=215.0)


def stages(tube='US1'):
    d = load(tube + '_HD_R2CT')
    t = d.arrays[A.global_timesteps]
    ms, labs = [], []
    for i, f in enumerate((0.0, 0.25, 0.5, 0.75, 1.0)):
        s = int(np.argmin(np.abs(t - f * t[-1])))
        crush = 450.0 - d.arrays[A.node_displacement][s][:, 2].max()
        ms.append(mesh(d, s, dx=230.0 * i))
        labs.append('%.0f mm' % crush)
    scene('pic_S16_%s_stages.png' % tube, ms, labs, (2200, 1300), label_z=485.0)


def us3():
    ms = [mesh(load('US3_HD_R2'), -1), mesh(load('US3_HD_R2C'), -1, dx=230.0)]
    scene('pic_S9_US3_R2_vs_R2C.png', ms, ['US3, rounded corners\n(S9b)', 'US3, rounded + stronger\ncorners (S9c)'],
          (1500, 1100), label_z=215.0)


if __name__ == '__main__':
    os.makedirs(FIG, exist_ok=True)
    all_tubes()
    stages('US1')
    stages('US4')
