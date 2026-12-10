"""Case 13c (S15) - pictures straight from the LS-DYNA d3plot files (no LS-PrePost needed), same method as Case 13
(post/make_S10_pictures.py there). Plastic strain at the deepest dent, bow impact 11 MJ, without and with the
strain-rate effect (C = 40.4 1/s, the larger effect), seen from the same camera.
Run from the Case13c folder:  python post/make_S15_pictures.py
Needs numpy, matplotlib, lasso-python, pyvista. Run folders: runs/IMP_BOW_11MJ_C40 (this case) and
../Case13_Monopile_Dent/runs/IMP_BOW_11MJ (Case 13, no strain rate); set S15_RUNS / CASE13_RUNS to change them.
The deepest dent is read from results_S15/S15_curves.csv. d3plot states are written every 0.03 s in Case 13c and every
0.05 s in Case 13, so the file d3plotNN with NN = round(t / DT) + 1 holds the state closest to the deepest dent.
Also writes pic_S15_dent_11MJ_compare.png: the two pictures side by side with titles."""
import csv, os, shutil, tempfile
import matplotlib
import numpy as np
import pyvista as pv
from lasso.dyna import D3plot, ArrayType as A
from matplotlib.colors import ListedColormap

pv.OFF_SCREEN = True
CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = {'IMP_BOW_11MJ': os.environ.get('CASE13_RUNS', os.path.join(CASE, '..', 'Case13_Monopile_Dent', 'runs')),
        'IMP_BOW_11MJ_C40': os.environ.get('S15_RUNS', os.path.join(CASE, 'runs'))}
FIG = os.path.join(CASE, 'figures')
os.makedirs(FIG, exist_ok=True)
DT = {'IMP_BOW_11MJ': 0.05, 'IMP_BOW_11MJ_C40': 0.03}
_base = matplotlib.colormaps['YlOrRd'](np.linspace(0.15, 1, 240))
CMAP = ListedColormap(np.vstack([np.tile([0.78, 0.80, 0.83, 1.0], (16, 1)), _base]))   # grey band = elastic
BAR = dict(title='Plastic strain (-)', vertical=False, position_x=0.30, position_y=0.04, width=0.4, height=0.06,
           color='black', fmt='%.2f', n_labels=6, title_font_size=26, label_font_size=22)
CAM = [(30.0, -14.0, 0.0), (5.0, 0.0, 0.0), (0.0, 0.0, 1.0)]     # close-up of the dent at the waterline (m)

cur = {}
for r in csv.DictReader(open(os.path.join(CASE, 'results_S15', 'S15_curves.csv'))):
    cur.setdefault(r['run'], []).append((float(r['time_s']), float(r['dent_mm'])))


def poly(P, quads, cell=None):
    m = pv.PolyData(P, np.hstack([np.full((len(quads), 1), 4), quads]).ravel())
    if cell is not None:
        m.cell_data['pe'] = cell
    return m


def picture(job, fname):
    t_max, dmax = max(cur[job], key=lambda x: x[1])
    k = int(round(t_max / DT[job])) + 1
    tmp = tempfile.mkdtemp()
    try:
        shutil.copy(os.path.join(RUNS[job], job, 'd3plot'), os.path.join(tmp, 'd3plot'))
        shutil.copy(os.path.join(RUNS[job], job, 'd3plot%02d' % k), os.path.join(tmp, 'd3plot01'))
        d = D3plot(os.path.join(tmp, 'd3plot'), state_array_filter=[A.node_displacement, A.global_timesteps,
                                                                     A.element_shell_effective_plastic_strain])
        ts = d.arrays[A.global_timesteps][-1]
        X = d.arrays[A.node_displacement][-1] / 1000.0
        idx = d.arrays[A.element_shell_node_indexes]
        pe = d.arrays[A.element_shell_effective_plastic_strain][-1].max(axis=1)
        titles = [str(x) for x in d.arrays[A.part_titles]]
        plate = np.isin(d.arrays[A.element_shell_part_indexes],
                        [i for i, x in enumerate(titles) if 'rigid plate' in x.lower()])
        zc = d.arrays[A.node_coordinates][idx].mean(axis=1)[:, 2]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sel = ~plate & (np.abs(zc) <= 12000.0)
    print('%s: deepest dent %.0f mm at %.3f s -> d3plot%02d (state time %.3f s); largest plastic strain %.3f'
          % (job, dmax, t_max, k, ts, pe[sel].max()))
    p = pv.Plotter(off_screen=True, window_size=(1800, 1200))
    p.set_background('white')
    p.add_mesh(poly(X, idx[sel], pe[sel]), scalars='pe', cmap=CMAP, clim=(0, 0.10), smooth_shading=True,
               specular=0.25, show_scalar_bar=True, scalar_bar_args=BAR)
    p.add_mesh(poly(X, idx[plate]), color='#3f6fd1', opacity=0.25)
    p.camera_position = CAM
    p.screenshot(os.path.join(FIG, fname))
    p.close()
    return ts, pe[sel].max()


def compare(a, b, out):
    import matplotlib.pyplot as plt
    import matplotlib.image as mpimg
    fig, axs = plt.subplots(1, 2, figsize=(16, 6.4), dpi=120)
    for ax, (fn, title) in zip(axs, (a, b)):
        im = mpimg.imread(os.path.join(FIG, fn))
        ax.imshow(im[60:1150, 380:1420]); ax.axis('off')
        ax.set_title(title, fontsize=17, color='#191919', fontweight='bold')
    fig.suptitle('Plastic strain at the deepest dent, bow impact 11 MJ (same camera, same colour scale)',
                 fontsize=15, color='#666666', y=0.04)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.90, bottom=0.08, wspace=0.03)
    fig.savefig(os.path.join(FIG, out)); plt.close(fig)
    print('written', out)


if __name__ == '__main__':
    t1, e1 = picture('IMP_BOW_11MJ', 'pic_S15_dent_11MJ_no_rate.png')
    t2, e2 = picture('IMP_BOW_11MJ_C40', 'pic_S15_dent_11MJ_C40.png')
    compare(('pic_S15_dent_11MJ_no_rate.png', 'No strain rate (Case 13): dent 1006 mm'),
            ('pic_S15_dent_11MJ_C40.png', 'Strain rate, C = 40.4 1/s: dent 966 mm'),
            'pic_S15_dent_11MJ_compare.png')
