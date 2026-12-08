"""Case 19 (S20) - draws chart_S20_mode_shapes.png in figures/: the first mode shape along the tower and monopile
(from read_mode_shapes.py), each scaled to 1 at the tower top, for the seabed springs and the p-y soil models.
Left: the whole height. Right: close-up from the pile tip to 30 m above the seabed.
Run from the case folder:   python post/make_S20_mode_chart.py   (numpy, matplotlib)"""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(CASE, 'results_soil')
INK, INK2 = '#191919', '#666666'
RUNS = [('SOIL_NREL', 'NREL report springs at the seabed (0.1789 Hz)', '#191919', '-'),
        ('SOIL_PY40', 'p-y springs, $\\varphi$ 40° (0.1618 Hz)', '#9fc5f8', '-'),
        ('SOIL_PY38', 'p-y springs, $\\varphi$ 38° (0.1607 Hz)', '#3d85c6', '-'),
        ('SOIL_PY35', 'p-y springs, $\\varphi$ 35° (0.1580 Hz)', '#0b3d91', '-'),
        ('SOIL_PY38_WATER', 'p-y $\\varphi$ 38° + water (0.1598 Hz)', '#b45f06', '--')]
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 14, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2})


def shape(job):
    d = np.genfromtxt(os.path.join(RES, 'mode1_shape_%s.csv' % job), delimiter=',', names=True)
    u = d['u_x'] if np.abs(d['u_x']).max() >= np.abs(d['u_y']).max() else d['u_y']
    z = d['z_m']
    zs, idx = np.unique(np.round(z, 2), return_index=True)
    u = u[idx]
    return zs, u / u[np.argmax(zs)]                      # 1 at the tower top


fig, ax = plt.subplots(1, 2, figsize=(14, 8.5), gridspec_kw={'width_ratios': [1, 1.25]})
for a, (zlo, zhi, xlim) in zip(ax, ((-80, 150, (-0.05, 1.05)), (-80, 0, (-0.004, 0.08)))):
    for job, lab, c, ls in RUNS:
        z, u = shape(job)
        a.plot(u, z, color=c, lw=2.2, ls=ls, label=lab)
    a.axhline(-30, color='#a0522d', lw=1.4)
    a.axhspan(-80, -30, color='#f3e6d8', zorder=0)
    a.axhspan(-30, 0, color='#e8f1fb', zorder=0)
    a.axvline(0, color=INK2, lw=1)
    a.set_ylim(zlo, zhi); a.set_xlim(*xlim)
    a.set_xlabel('sideways movement in mode 1 (1 = tower top)')
    a.grid(color='#e6e6e6')
ax[0].set_ylabel('height above the sea surface (m)')
ax[0].text(0.6, -55, 'soil', color='#a0522d', fontsize=13); ax[0].text(0.6, -18, 'water', color='#3d85c6', fontsize=13)
ax[0].text(0.6, 60, 'tower', color=INK2, fontsize=13)
ax[1].text(0.055, -29.5, 'seabed', color='#a0522d', fontsize=13, va='bottom')
ax[0].set_title('Whole height', loc='left', color=INK)
ax[1].set_title('Close-up: monopile in the water and the soil', loc='left', color=INK)
ax[1].legend(frameon=False, fontsize=12, loc='lower right')
fig.suptitle('Case 19 - first mode shape of the IEA 15 MW tower + monopile (Abaqus shell model)', x=0.01, ha='left',
             color=INK)
fig.tight_layout(); os.makedirs(os.path.join(CASE, 'figures'), exist_ok=True)
fig.savefig(os.path.join(CASE, 'figures', 'chart_S20_mode_shapes.png'), dpi=150)
for job, *_ in RUNS:
    z, u = shape(job)
    print(job, 'at seabed %.4f, at pile tip %.4f, min %.4f at z %.1f' % (np.interp(-30, z, u), u[0], u.min(), z[np.argmin(u)]))
