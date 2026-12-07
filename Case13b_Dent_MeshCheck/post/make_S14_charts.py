"""Case 13b (S14) - draws figures/chart_S14_force_dent.png: force against dent with the normal Case 13 mesh (h),
h / 2 (M2) and h / 4 (M4), and the DNV-RP-C204 Eq. 3.6 curve. Reads the binout files of this case and of Case 13.
Run from the case folder after post/post_S14.py:   python post/make_S14_charts.py   (numpy, matplotlib, lasso-python)"""
import math, os, re
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from lasso.dyna import Binout

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C13 = os.path.join(CASE, '..', 'Case13_Monopile_Dent', 'runs')
RUNS = os.path.join(CASE, 'runs')
FIG = os.path.join(CASE, 'figures')
D, GAP = 1.0e4, 10.0
INK, INK2, RED = '#191919', '#666666', '#ec4647'
BLUES = ('#9fc5f2', '#257de0', '#0b3d91')
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 14, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2})


def curve(root, job):
    head = open(os.path.join(root, job, job + '.k')).read(1500)
    pn, bn = map(int, re.search(r'plate node (\d+), back node (\d+)', head).groups())
    b = Binout(os.path.join(root, job, 'binout*'))
    rt = np.array(b.read('rcforc', 'time'))
    fx = np.abs(np.array(b.read('rcforc', 'x_force'))[:, 0]) * 4
    nt = np.array(b.read('nodout', 'time'))
    ids = list(b.read('nodout', 'ids'))
    ux = np.array(b.read('nodout', 'x_displacement'))
    dent = -ux[:, ids.index(pn)] + ux[:, ids.index(bn)] - GAP
    F = np.interp(nt, rt, fx)
    i = int(np.argmax(dent)) + 1
    return dent[:i] / D, F[:i] / 1e6, head


def dnv(head, w):
    dt = int(re.search(r'D/t (\d+)', head).group(1)); t = D / dt
    fy = float(re.search(r'fy (\d+) MPa', head).group(1)); bd = float(re.search(r'B/D ([\d.]+)', head).group(1))
    return fy * t * t / 4 * math.sqrt(D / t) * (22 + 1.2 * bd) * w ** (1.925 / (3.5 + bd)) / 1e6


fig, ax = plt.subplots(1, 2, figsize=(15, 6.2))
w = np.linspace(0, 0.25, 200)
a = ax[0]
for (root, job, lab, c) in ((C13, 'DT160_B0p5', 'mesh h (Case 13)', BLUES[0]), (RUNS, 'DT160_B0p5_M2', 'mesh h / 2', BLUES[1]),
                            (RUNS, 'DT160_B0p5_M4', 'mesh h / 4', BLUES[2])):
    x, y, head = curve(root, job)
    a.plot(x, y, color=c, lw=2.2, label=lab)
a.plot(w, dnv(head, w), color=RED, lw=2, ls='--', label='DNV-RP-C204 Eq. 3.6')
a.set_title('D/t 160, tube 4 D long', loc='left', color=INK)
a.set_xlim(0, 0.25); a.set_ylim(0, 90)
a = ax[1]
for dtj, cs in (('DT160_B0p5_L16', (BLUES[0], BLUES[2])), ('DT240_B0p5_L16', ('#f6b26b', '#b45f06'))):
    x, y, head = curve(C13, dtj)
    a.plot(x, y, color=cs[0], lw=2.2, label='D/t %s, mesh h' % dtj[2:5].lstrip('0'))
    x, y, _ = curve(RUNS, dtj + '_M2')
    a.plot(x, y, color=cs[1], lw=2.2, ls=(0, (6, 2)), label='D/t %s, mesh h / 2' % dtj[2:5].lstrip('0'))
    a.plot(w, dnv(head, w), color=RED, lw=1.5, ls='--', alpha=0.6 if '240' in dtj else 1.0)
a.plot([], [], color=RED, lw=1.5, ls='--', label='DNV (upper 160, lower 240)')
a.set_title('tubes 16 D long', loc='left', color=INK)
a.set_xlim(0, 0.25); a.set_ylim(0, 60)
for a in ax:
    a.set_xlabel('dent / D'); a.set_ylabel('force (MN)'); a.grid(color='#e6e6e6'); a.legend(frameon=False, fontsize=12)
fig.suptitle('Case 13b - is the dent mesh-converged?  (D = 10 m, plate B = 0.5 D)', x=0.01, ha='left', color=INK)
fig.tight_layout()
os.makedirs(FIG, exist_ok=True)
fig.savefig(os.path.join(FIG, 'chart_S14_force_dent.png'), dpi=150)
print('saved')
