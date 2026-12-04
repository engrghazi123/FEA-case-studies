"""Case 13 - four portrait slides (1080 x 1350 px) for a LinkedIn carousel, from the result tables and the d3plot files.

  linkedin/slide1_length.png    hook: dent from 11 MJ, FE / DNV, against the tube length
  linkedin/slide2_sections.png  cross-sections of the 4 D and the 16 D tube (deformation drawn 3 x larger)
  linkedin/slide3_dent.png      the dent of the 16 D tube at 11 MJ, plastic strain; the ship plate as an outline
  linkedin/slide4_monopile.png  step 2: the real IEA 15 MW monopile, dent at 11 MJ against DNV

Run from the case folder after post/post_S10.py and post/post_S10_step2.py:   python post/make_S10_carousel.py
Needs: numpy, matplotlib, lasso-python, pyvista.
"""
import csv
import os
import shutil
import sys
import tempfile

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pyvista as pv
from lasso.dyna import D3plot, ArrayType as A

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_S10_pictures as P                                       # noqa: E402  (d3plot helpers)

pv.OFF_SCREEN = True
CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = P.RUNS
OUT = os.environ.get('CASE13_LINKEDIN', os.path.join(CASE, 'linkedin'))
D = 1.0e4
INK, INK2, GRID, RED = '#191919', '#5c5c5c', '#e6e6e6', '#ec4647'
BLUES = ('#9fc5f2', '#257de0', '#0b3d91')
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 17, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2})


def table(name):
    with open(os.path.join(CASE, name)) as f:
        return list(csv.DictReader(l for l in f if not l.startswith('#')))


def slide(n, title, title2=None, sub=None):
    fig = plt.figure(figsize=(10.8, 13.5), dpi=100)
    fig.text(0.06, 0.955, title, fontsize=34, weight='bold', color=INK, va='top')
    y = 0.905
    if title2:
        fig.text(0.06, y, title2, fontsize=34, weight='bold', color='#257de0', va='top')
        y -= 0.05
    if sub:
        fig.text(0.06, y - 0.005, sub, fontsize=17, color=INK2, va='top', linespacing=1.45)
    fig.text(0.06, 0.025, 'LS-DYNA case study  ·  dent in a monopile from a ship impact', fontsize=14, color=INK2)
    fig.text(0.94, 0.025, '%d / 4' % n, fontsize=14, color=INK2, ha='right')
    return fig


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, name)
    fig.savefig(out)
    plt.close(fig)
    print('written', out)


# ------------------------------------------------------------------ slide 1
def slide1():
    rows = table('results_S10c/S10c_length_study.csv')
    fig = slide(1, 'A ship hits a monopile.', 'How deep is the dent?',
                'DNV-RP-C204 gives a formula for the dent. I checked it with LS-DYNA:\n'
                'a 10 m steel tube hit by a flat ship side with 11 MJ (DNV-OS-A101).')
    ax = fig.add_axes([0.14, 0.20, 0.66, 0.56])
    for dt, col in zip(('80', '160', '240'), BLUES):
        xs = [float(r['L_over_D']) for r in rows if r['D_over_t'] == dt]
        ys = [float(r['ratio_11MJ']) for r in rows if r['D_over_t'] == dt]
        ax.plot(xs, ys, 'o-', color=col, lw=3, ms=11, mec='white', mew=2)
        ax.text(xs[-1] + 0.6, ys[-1], 'D/t %s' % dt, color=col, fontsize=17, va='center', weight='bold')
    ax.axhline(1, color=RED, lw=2, ls=(0, (6, 4)))
    ax.text(26.5, 1.03, 'DNV formula', color=RED, fontsize=16, va='bottom', ha='right')
    ax.set_xlim(0, 27)
    ax.set_ylim(0.8, 2.1)
    ax.set_xticks([4, 8, 12, 16, 24])
    ax.set_xlabel('Tube length / diameter', color=INK)
    ax.set_ylabel('Dent:  LS-DYNA / DNV formula', color=INK)
    ax.grid(color=GRID)
    ax.set_axisbelow(True)
    top = max(float(r['ratio_11MJ']) for r in rows)
    fig.text(0.06, 0.125, 'Far from stiff ends (seabed, flange) the dent is\nup to %.2f x deeper than the formula says.' % top,
             fontsize=20, color=INK, weight='bold', va='top', linespacing=1.4)
    save(fig, 'slide1_length.png')


# ------------------------------------------------------------------ slide 2
def rings(job, scale):
    t, dent, W = P.dent_curve(job, 4)
    t11 = np.interp(P.E_SHIP, W, t)
    d = D3plot(os.path.join(RUNS, job, 'd3plot'), state_array_filter=[A.node_displacement, A.global_timesteps])
    s = int(np.argmin(np.abs(d.arrays[A.global_timesteps] - t11)))
    X0 = d.arrays[A.node_coordinates]
    X = d.arrays[A.node_displacement][s]
    titles = [str(x) for x in d.arrays[A.part_titles]]
    part = d.arrays[A.element_shell_part_indexes]
    idx = d.arrays[A.element_shell_node_indexes]
    tube = np.unique(idx[~np.isin(part, [i for i, x in enumerate(titles) if 'rigid plate' in x.lower()])])
    zmid = X0[tube, 2].max()
    out = {}
    for k, z in (('dent', zmid), ('2D', zmid - 2 * D)):
        n = tube[np.abs(X0[tube, 2] - z) < 1.0]
        Y = X0[n] + scale * (X[n] - X0[n])
        r = np.r_[np.c_[Y[:, 1], Y[:, 0]], np.c_[-Y[:, 1], Y[:, 0]]]
        r = r[np.argsort(np.arctan2(r[:, 1], r[:, 0]))]
        out[k] = (np.r_[r, r[:1]], D - (X[n, 0].max() - X[n, 0].min()))
    return out


def slide2():
    fig = slide(2, 'Why? A long tube flattens', 'over its whole length',
                'Cross-sections when 11 MJ has been taken in (D/t 160).\nThe deformation is drawn 3 x larger, so you can see it.')
    th = np.linspace(0, 2 * np.pi, 300)
    for i, (job, lab) in enumerate((('DT160_B0p5', 'Fixed ends 2 D from the dent'),
                                    ('DT160_B0p5_L16', 'Fixed ends 8 D from the dent'))):
        ax = fig.add_axes([0.08, 0.43 - 0.34 * i, 0.84, 0.32])
        r = rings(job, 3.0)
        ax.plot(5000 * np.cos(th), 5000 * np.sin(th), color='#b8b8b8', lw=1.3, ls=(0, (4, 3)))
        ax.plot(*r['2D'][0].T, color=BLUES[2], lw=2.6)
        ax.plot(*r['dent'][0].T, color=RED, lw=2.6)
        ax.annotate('', xy=(0, 5300), xytext=(0, 7400), arrowprops=dict(arrowstyle='->', color=INK2, lw=2))
        ax.text(250, 6900, 'ship', color=INK2, fontsize=15)
        ax.set_aspect('equal')
        ax.set_xlim(-26000, 6000)
        ax.set_ylim(-5600, 7600)
        ax.set_axis_off()
        ax.text(-25500, 4300, lab.replace(' from', '\nfrom'), fontsize=19, weight='bold', color=INK, va='top',
                linespacing=1.3)
        ax.text(-25500, 300, 'height lost (true size):\nat the dent  %.0f mm\n2 D away    %.0f mm'
                % (r['dent'][1], max(r['2D'][1], 0)), fontsize=16, color=INK2, va='top', linespacing=1.5,
                family='DejaVu Sans Mono')
    h = [plt.Line2D([], [], color=c, lw=3) for c in (RED, BLUES[2], '#b8b8b8')]
    fig.legend(h, ['at the dent', '2 D (20 m) away', 'original circle'], loc='lower center', ncol=3,
               frameon=False, fontsize=15, bbox_to_anchor=(0.5, 0.055))
    save(fig, 'slide2_sections.png')


# ------------------------------------------------------------------ slide 3 and 4: 3D pictures
def plate_outline(P_, quads):
    m = P.poly(P_, quads).clean(tolerance=1e-6)
    return m.extract_feature_edges(boundary_edges=True, feature_edges=False, manifold_edges=False, non_manifold_edges=False)


def render_img(tube, outline, cam, size, vmax):
    p = pv.Plotter(off_screen=True, window_size=size)
    p.set_background('white')
    p.add_mesh(tube, scalars='pe', cmap=P.CMAP, clim=(0, vmax), smooth_shading=True, specular=0.25, show_scalar_bar=False)
    p.add_mesh(outline, color='#1f4fb5', line_width=5)
    p.camera_position = cam
    img = p.screenshot(return_img=True)
    p.close()
    return img


def _merged_outline(blocks):
    m = blocks[0].merge(blocks[1:]).clean(tolerance=1e-3)
    return m.extract_feature_edges(boundary_edges=True, feature_edges=False, manifold_edges=False, non_manifold_edges=False)


def colourbar(fig, vmax, rect):
    cax = fig.add_axes(rect)
    sm = plt.cm.ScalarMappable(cmap=P.CMAP, norm=plt.Normalize(0, vmax))
    cb = fig.colorbar(sm, cax=cax, orientation='horizontal')
    cb.set_label('plastic strain (-)', color=INK2, fontsize=14)
    cb.outline.set_visible(False)


def slide3():
    job = 'DT160_B0p5_L16'
    t, dent, W = P.dent_curve(job, 4)
    t11 = np.interp(P.E_SHIP, W, t)
    d = D3plot(os.path.join(RUNS, job, 'd3plot'), state_array_filter=[A.node_displacement, A.global_timesteps,
                                                                       A.element_shell_effective_plastic_strain])
    s = int(np.argmin(np.abs(d.arrays[A.global_timesteps] - t11)))
    X, idx, pe, plate = P.parts(d, s)
    X0 = d.arrays[A.node_coordinates]
    zmid = X0[:, 2].max()
    near = np.abs(X0[idx].mean(axis=1)[:, 2] - zmid) <= 20000.0
    tb, pb = [], []
    for sy in (1, -1):
        for sz in (1, -1):
            Q = X.copy()
            Q[:, 1] *= sy
            Q[:, 2] = zmid + sz * (Q[:, 2] - zmid)
            Q = np.c_[Q[:, 2] - zmid, Q[:, 1], Q[:, 0]] / 1000.0
            fl = (lambda q: q) if sy * sz > 0 else (lambda q: q[:, ::-1])
            tb.append(P.poly(Q, fl(idx[~plate & near]), pe[~plate & near]))
            pb.append(P.poly(Q, fl(idx[plate])))
    tube = tb[0].merge(tb[1:])
    outline = plate_outline(np.vstack([b.points for b in pb]), None) if False else _merged_outline(pb)
    img = render_img(tube, outline, [(-11.0, -13.0, 15.0), (0.0, 0.0, 3.0), (0.0, 0.0, 1.0)], (1080, 980), 0.08)
    row = {r['job']: r for r in table('results_S10c/S10c_length_study.csv')}[job]
    fig = slide(3, 'The dent at 11 MJ', None,
                'Tube 16 D long, D/t 160. Colour = where the steel has yielded.\nBlue frame = the flat ship side (B = 0.5 D).')
    ax = fig.add_axes([0.0, 0.20, 1.0, 0.62])
    ax.imshow(img)
    ax.set_axis_off()
    colourbar(fig, 0.08, [0.30, 0.165, 0.40, 0.016])
    fig.text(0.06, 0.085, 'Dent: LS-DYNA %s mm,  DNV formula %s mm  (%.1f x)'
             % (row['dent_11MJ_FE_mm'], row['dent_11MJ_DNV_mm'], float(row['ratio_11MJ'])),
             fontsize=18, color=INK, weight='bold')
    save(fig, 'slide3_dent.png')


def slide4():
    job = 'IMP_BOW_11MJ'
    t, dent, _ = P.dent_curve(job, 1)
    k = int(round(t[int(np.argmax(dent))] / 0.05)) + 1
    tmp = tempfile.mkdtemp()
    try:
        shutil.copy(os.path.join(RUNS, job, 'd3plot'), os.path.join(tmp, 'd3plot'))
        shutil.copy(os.path.join(RUNS, job, 'd3plot%02d' % k), os.path.join(tmp, 'd3plot01'))
        d = D3plot(os.path.join(tmp, 'd3plot'), state_array_filter=[A.node_displacement, A.global_timesteps,
                                                                     A.element_shell_effective_plastic_strain])
        X, idx, pe, plate = P.parts(d, -1)
        X0 = d.arrays[A.node_coordinates]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    Q = X / 1000.0
    sel = ~plate & (np.abs(X0[idx].mean(axis=1)[:, 2]) <= 14000.0)
    img = render_img(P.poly(Q, idx[sel], pe[sel]), plate_outline(Q, idx[plate]),
                     [(36.0, -17.0, 3.0), (5.0, 0.0, -0.5), (0.0, 0.0, 1.0)], (1080, 940), 0.10)
    rows = table('results_S10s2/S10_step2_results.csv')
    fig = slide(4, 'On the real monopile', 'DNV is close',
                'IEA 15 MW monopile: seabed 3 D below, flange 1.5 D above the impact.\n'
                'The stiff parts are close, so the tube cannot flatten far.')
    ax = fig.add_axes([0.0, 0.27, 1.0, 0.50])
    ax.imshow(img)
    ax.set_axis_off()
    colourbar(fig, 0.10, [0.30, 0.235, 0.40, 0.016])
    y = 0.175
    fig.text(0.06, y, 'Impact', fontsize=16, color=INK2, weight='bold')
    fig.text(0.56, y, 'LS-DYNA', fontsize=16, color=INK2, weight='bold', ha='right')
    fig.text(0.76, y, 'DNV', fontsize=16, color=INK2, weight='bold', ha='right')
    fig.text(0.94, y, 'diff.', fontsize=16, color=INK2, weight='bold', ha='right')
    for i, r in enumerate(rows):
        yy = y - 0.032 * (i + 1)
        fig.text(0.06, yy, r['case'].split(' (')[0], fontsize=16, color=INK)
        fig.text(0.56, yy, '%s mm' % r['dent_max_FE_mm'], fontsize=16, color=INK, ha='right')
        fig.text(0.76, yy, '%s mm' % r['dent_DNV_mm'], fontsize=16, color=INK, ha='right')
        fig.text(0.94, yy, '%+.0f %%' % (100 * (float(r['FE_over_DNV']) - 1)), fontsize=16, color=INK, ha='right',
                 weight='bold')
    save(fig, 'slide4_monopile.png')


if __name__ == '__main__':
    slide1()
    slide2()
    slide3()
    slide4()
