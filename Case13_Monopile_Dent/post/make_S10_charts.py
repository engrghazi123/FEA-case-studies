"""Case 13 - draws the four charts in figures/:
  chart_S10b_length.png          force against dent, D/t 160, tube 4 / 8 / 12 D long, with the DNV curve
  chart_S10c_length_11MJ.png     11 MJ dent FE / DNV against the tube length (from results_S10c)
  chart_S10_cross_sections.png   cross-sections at 11 MJ, tube 4 D and 16 D long (from the d3plot files)
  chart_S10_step2_force_dent.png step 2: force against dent on the IEA 15 MW monopile, 3 ship impacts

Run from the case folder after post/post_S10.py and post/post_S10_step2.py:   python post/make_S10_charts.py
Needs: numpy, matplotlib, lasso-python. The cross-sections need the d3plot files of DT160_B0p5 and DT160_B0p5_L16.
"""
import csv
import math
import os
import re

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from lasso.dyna import Binout, D3plot, ArrayType as A

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(CASE, 'runs')
FIG = os.environ.get('CASE13_FIG', os.path.join(CASE, 'figures'))   # another folder for checking
D = 1.0e4
GAP = 10.0
E_SHIP = 11.0e9
INK, INK2, GRID, RED = '#191919', '#666666', '#e6e6e6', '#ec4647'
BLUES = ('#9fc5f2', '#257de0', '#0b3d91')
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 15, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2})


def table(name):
    with open(os.path.join(CASE, name)) as f:
        return list(csv.DictReader(l for l in f if not l.startswith('#')))


def header(job):
    return open(os.path.join(RUNS, job, job + '.k')).read(1500)


def curve(job, factor):
    """Dent (mm), contact force (N) and work on the dent (N*mm) against time. factor = 4 for the quarter models."""
    h = header(job)
    plate, back = map(int, re.search(r'plate node (\d+), back node (\d+)', h).groups())
    b = Binout(os.path.join(RUNS, job, 'binout*'))
    nt = np.array(b.read('nodout', 'time'))
    ids = list(b.read('nodout', 'ids'))
    ux = np.array(b.read('nodout', 'x_displacement'))
    dent = -ux[:, ids.index(plate)] + ux[:, ids.index(back)] - GAP
    F = np.abs(np.array(b.read('rcforc', 'x_force')))
    F = (F[:, 0] if F.ndim > 1 else F) * factor
    F = np.interp(nt, np.array(b.read('rcforc', 'time')), F)
    W = np.concatenate([[0.0], np.cumsum(0.5 * (F[1:] + F[:-1]) * np.diff(dent))])
    return nt, dent, F, W


def dnv_force(w_mm, t, fy, bd):
    Rc = fy * t * t / 4 * math.sqrt(D / t)
    return Rc * (22 + 1.2 * bd) * (np.asarray(w_mm) / D) ** (1.925 / (3.5 + bd))


def save(fig, name):
    out = os.path.join(FIG, name)
    fig.savefig(out)
    plt.close(fig)
    print('written', out)


# ---------------------------------------------------------------- 1. length study, force against dent (S10b)
def chart_length_curves():
    fig = plt.figure(figsize=(10.8, 10.8), dpi=100)
    ax = fig.add_axes([0.11, 0.13, 0.60, 0.62])
    rows = {r['job']: r for r in table('results_S10b/S10b_length_study.csv')}
    for job, col, lab in (('DT160_B0p5', BLUES[0], 'tube 4 D long (step 1)'),
                          ('DT160_B0p5_L8', BLUES[1], '8 D long'),
                          ('DT160_B0p5_L12', BLUES[2], '12 D long')):
        _, dent, F, _ = curve(job, 4)
        s = dent <= 0.25 * D
        ax.plot(dent[s] / D, F[s] / 1e6, color=col, lw=2.6)
        dy = -1.5 if job.endswith('L12') else 0.0                      # keep clear of the DNV label
        ax.text(0.255, F[s][-1] / 1e6 + dy, lab, color=col, fontsize=14, va='center')
    w = np.linspace(0.05, 0.25, 50) * D
    fd = dnv_force(w, D / 160, 335.0, 0.5) / 1e6
    ax.plot(w / D, fd, color=RED, lw=2.4, ls=(0, (6, 4)))
    ax.text(0.255, fd[-1] - 2.0, 'DNV-RP-C204, Eq. 3.6', color=RED, fontsize=14, va='center')
    ax.set_xlim(0, 0.25)
    ax.set_ylim(0, None)
    ax.set_xlabel('Dent depth / D', color=INK)
    ax.set_ylabel('Force on the whole tube (MN)', color=INK)
    ax.grid(color=GRID)
    ax.set_axisbelow(True)
    fig.text(0.05, 0.95, 'A longer tube dents much more easily', fontsize=26, weight='bold', color=INK, va='top')
    fig.text(0.05, 0.89, 'LS-DYNA, D = 10 m, D/t = 160, rigid plate B = 0.5 D, both tube ends fixed.\n'
             'Same tube, only the distance from the dent to the fixed ends changes.', fontsize=14.5, color=INK2,
             va='top', linespacing=1.45)
    d = [rows[j]['dent_11MJ_FE_mm'] for j in ('DT160_B0p5', 'DT160_B0p5_L8', 'DT160_B0p5_L12')]
    fig.text(0.05, 0.035, 'At 11 MJ the dent is %s / %s / %s mm for 4 / 8 / 12 D (DNV formula: %s mm). '
             'Not converged with length.' % (*d, rows['DT160_B0p5']['dent_11MJ_DNV_mm']), fontsize=13, color=INK2)
    save(fig, 'chart_S10b_length.png')


# ---------------------------------------------------------------- 2. length study, 11 MJ dent ratio (S10c)
def chart_length_ratio():
    out = table('results_S10c/S10c_length_study.csv')
    fig = plt.figure(figsize=(10.8, 10.8), dpi=100)
    ax = fig.add_axes([0.12, 0.2, 0.62, 0.55])
    cols = dict(zip(('80', '160', '240'), BLUES))
    for dt in ('80', '160', '240'):
        xs = [float(x['L_over_D']) for x in out if x['D_over_t'] == dt]
        ys = [float(x['ratio_11MJ']) for x in out if x['D_over_t'] == dt]
        ax.plot(xs, ys, 'o-', color=cols[dt], lw=2.6, ms=9, mec='white', mew=2)
        ax.text(xs[-1] + 0.5, ys[-1], 'D/t = %s' % dt, color=cols[dt], fontsize=15, va='center', weight='bold')
    ax.axhline(1, color=RED, lw=1.8, ls=(0, (6, 4)))
    ax.text(24.5, 1.03, 'DNV-RP-C204\nEq. 3.6', color=RED, fontsize=13, va='bottom')
    ax.set_xlim(0, 26)
    ax.set_ylim(0.8, 2.1)
    ax.set_xticks([4, 8, 12, 16, 24])
    ax.set_xlabel('Tube length / D  (both ends fixed, dent at mid-length)', color=INK)
    ax.set_ylabel('Dent from 11 MJ:  FE / DNV', color=INK)
    ax.grid(color=GRID)
    ax.set_axisbelow(True)
    fig.text(0.05, 0.95, 'Far from stiff ends, the tube dents', fontsize=26, weight='bold', color=INK, va='top')
    fig.text(0.05, 0.90, 'up to twice as deep as the DNV curve says', fontsize=26, weight='bold', color='#257de0', va='top')
    fig.text(0.05, 0.845, 'LS-DYNA, D = 10 m tube, rigid flat plate B = 0.5 D, 11 MJ (5000 t at 2 m/s, DNV-OS-A101).',
             fontsize=14, color=INK2, va='top')
    fig.text(0.05, 0.05, 'The answer settles at about 12 D (D/t 80) to 16 D (D/t 160); D/t 240 still grows at 16 D.\n'
             'A real monopile has stiff parts (seabed, flange) closer than that: step 2 models them.',
             fontsize=13, color=INK2, linespacing=1.45)
    save(fig, 'chart_S10c_length_11MJ.png')


# ---------------------------------------------------------------- 3. cross-sections at 11 MJ (d3plot)
def sections(job):
    """Full rings (y, x in mm) at the dent and 1 D and 2 D away, in the d3plot state closest to 11 MJ."""
    t, dent, F, W = curve(job, 4)
    t11 = np.interp(E_SHIP, W, t)
    d = D3plot(os.path.join(RUNS, job, 'd3plot'), state_array_filter=[A.node_displacement, A.global_timesteps])
    times = d.arrays[A.global_timesteps]
    s = int(np.argmin(np.abs(times - t11)))
    X0 = d.arrays[A.node_coordinates]
    X = d.arrays[A.node_displacement][s]
    titles = [str(x) for x in d.arrays[A.part_titles]]
    part = d.arrays[A.element_shell_part_indexes]
    idx = d.arrays[A.element_shell_node_indexes]
    plate = [i for i, x in enumerate(titles) if 'rigid plate' in x.lower()]
    tube_nodes = np.unique(idx[~np.isin(part, plate)])
    zmid = X0[tube_nodes, 2].max()                    # the quarter model ends at the dent plane
    out = {}
    for k, z in (('dent', zmid), ('1D', zmid - D), ('2D', zmid - 2 * D)):
        n = tube_nodes[np.abs(X0[tube_nodes, 2] - z) < 1.0]
        y, x = X[n, 1], X[n, 0]
        ring = np.r_[np.c_[y, x], np.c_[-y, x]]          # mirror the half ring
        ang = np.arctan2(ring[:, 1], ring[:, 0])
        ring = ring[np.argsort(ang)]
        out[k] = (np.r_[ring, ring[:1]], D - (x.max() - x.min()))
    return out


def chart_sections():
    fig = plt.figure(figsize=(12, 8.3), dpi=100)
    fig.text(0.04, 0.965, 'Far from the fixed ends, the whole tube flattens', fontsize=24, weight='bold', color=INK, va='top')
    fig.text(0.04, 0.91, 'LS-DYNA, D = 10 m, D/t = 160, rigid plate B = 0.5 D. Cross-sections when 11 MJ has been\n'
             'absorbed, true scale. Grey dashed line: the original circle.', fontsize=13.5, color=INK2, va='top',
             linespacing=1.45)
    th = np.linspace(0, 2 * np.pi, 400)
    style = (('2D', BLUES[2], '2 D (20 m) away'), ('1D', BLUES[1], '1 D (10 m) away'), ('dent', RED, 'at the dent'))
    for i, (job, title) in enumerate((('DT160_B0p5', 'Tube 4 D long\n(fixed ends 2 D from the dent)'),
                                      ('DT160_B0p5_L16', 'Tube 16 D long\n(fixed ends 8 D from the dent)'))):
        ax = fig.add_axes([0.04 + 0.49 * i, 0.12, 0.44, 0.62])
        sec = sections(job)
        ax.plot(5000 * np.cos(th), 5000 * np.sin(th), color='#b8b8b8', lw=1.2, ls=(0, (4, 3)))
        for k, col, lab in style:
            ring, _ = sec[k]
            ax.plot(ring[:, 0], ring[:, 1], color=col, lw=2.2, label=lab)
        ax.annotate('', xy=(0, 5150), xytext=(0, 6400), arrowprops=dict(arrowstyle='->', color=INK2, lw=1.6))
        ax.text(150, 6000, 'ship', color=INK2, fontsize=13)
        ax.set_title(title, fontsize=15, color=INK, pad=6)
        ax.set_aspect('equal')
        ax.set_xlim(-5600, 5600)
        ax.set_ylim(-5600, 6600)
        ax.set_axis_off()
        ax.text(0, -5950, 'Height lost:  dent %.0f mm   1 D %.0f mm   2 D %.0f mm'
                % (sec['dent'][1], sec['1D'][1], max(sec['2D'][1], 0.0)), ha='center', fontsize=13, color=INK2)
    h = [plt.Line2D([], [], color=c, lw=2.5) for _, c, _ in style]
    fig.legend(h, [l for _, _, l in style], loc='lower center', ncol=3, frameon=False, fontsize=13)
    save(fig, 'chart_S10_cross_sections.png')


# ---------------------------------------------------------------- 4. step 2, IEA 15 MW monopile
def chart_step2():
    rows = {r['run']: r for r in table('results_S10s2/S10_step2_results.csv')}
    fig = plt.figure(figsize=(10.8, 10.8), dpi=100)
    ax = fig.add_axes([0.11, 0.17, 0.56, 0.58])
    t_wall = float(re.search(r'wall at the impact height ([\d.]+) mm', header('IMP_BOW_11MJ')).group(1))
    jobs = (('IMP_BOW_25MJ', BLUES[2], 'Bow, 24.75 MJ\n5500 t at 3 m/s', 0.72),
            ('IMP_SIDE_14MJ', BLUES[1], 'Sideways, 14 MJ\n7000 t at 2 m/s', 0.52),
            ('IMP_BOW_11MJ', '#7fb2ee', 'Bow, 11 MJ\n5500 t at 2 m/s', 0.32))
    for job, col, lab, yl in jobs:
        _, dent, F, _ = curve(job, 1)
        i = int(np.argmax(dent))
        ax.plot(dent[:i + 1], F[:i + 1] / 1e6, color=col, lw=2.6)
        ax.plot(dent[i], F[i] / 1e6, 'o', color=col, ms=9)
        r = rows[job]
        dnv = float(r['dent_DNV_mm'])
        ax.plot(dnv, dnv_force(dnv, t_wall, 335.0, 0.5) / 1e6, 'D', color=RED, ms=7)
        fig.text(0.70, yl + 0.035, lab, color=col, fontsize=15, weight='bold', va='top', linespacing=1.4)
        fig.text(0.70, yl - 0.03, 'dent: FE %s mm\n        DNV %s mm (%+.0f %%)'
                 % (r['dent_max_FE_mm'], r['dent_DNV_mm'], 100 * (float(r['FE_over_DNV']) - 1)),
                 color=INK2, fontsize=13, va='top', linespacing=1.4)
    w = np.linspace(500, 1800, 60)
    ax.plot(w, dnv_force(w, t_wall, 335.0, 0.5) / 1e6, color=RED, lw=2.2, ls=(0, (6, 4)))
    ax.text(1780, 19.0, 'DNV-RP-C204 Eq. 3.6\n(diamonds: DNV dent\nfor the same energy)', color=RED, fontsize=11.5,
            ha='right', va='top')
    ax.set_xlim(0, 1800)
    ax.set_ylim(0, 34)
    ax.set_xlabel('Dent depth (mm)', color=INK)
    ax.set_ylabel('Contact force (MN)', color=INK)
    ax.grid(color=GRID)
    ax.set_axisbelow(True)
    fig.text(0.05, 0.95, 'On the real monopile, the dent is close', fontsize=26, weight='bold', color=INK, va='top')
    pc = [100 * (float(r['FE_over_DNV']) - 1) for r in rows.values()]
    fig.text(0.05, 0.895, 'to the DNV value: %+.0f %% to %+.0f %%' % (min(pc), max(pc)), fontsize=26, weight='bold', color='#257de0', va='top')
    fig.text(0.05, 0.835, 'LS-DYNA, IEA 15 MW monopile (D 10 m, wall %.1f mm at the waterline, seabed 3 D below, flange 1.5 D\n'
             'above), rigid ship plate B = 0.5 D at the waterline. FE curves up to the deepest dent (dots).' % t_wall,
             fontsize=13, color=INK2, va='top', linespacing=1.45)
    fig.text(0.05, 0.045, 'The stiff parts are close to the impact, so the tube cannot flatten over a long length\n'
             '(the length study: a plain tube far from stiff parts dents up to 2 x the DNV value).',
             fontsize=13, color=INK2, linespacing=1.45)
    save(fig, 'chart_S10_step2_force_dent.png')


if __name__ == '__main__':
    chart_length_curves()
    chart_length_ratio()
    chart_sections()
    chart_step2()
