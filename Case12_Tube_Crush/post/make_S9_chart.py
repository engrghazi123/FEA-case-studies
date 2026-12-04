"""Case 12 - draws figures/chart_S9_mean_force.png from the three result tables.

Run from the case folder after post/post_S9.py:   python post/make_S9_chart.py
Needs: numpy, matplotlib.
"""
import csv
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def table(name):
    with open(os.path.join(CASE, name)) as f:
        return list(csv.DictReader(l for l in f if not l.startswith('#')))


s9 = table('results_S9/S9_results.csv')
s9b = {r['tube']: r for r in table('results_S9b/S9b_results.csv')}
s9c = {r['tube']: r for r in table('results_S9c/S9c_results.csv')}
test = [float(r['test_Pm_kN']) for r in s9]
pp = [float(r['PP_Pm']) / p for r, p in zip(s9, test)]
hd = [float(r['HD_Pm']) / p for r, p in zip(s9, test)]
r2 = [float(s9b[r['tube']]['HD_R2_Pm']) / p for r, p in zip(s9, test)]
r2c = [float(s9c[r['tube']]['R2C_Pm']) / p for r, p in zip(s9, test)]

INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 15, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2})
fig = plt.figure(figsize=(10.8, 10.8), dpi=100)
ax = fig.add_axes([0.11, 0.27, 0.84, 0.50])
x = np.arange(len(s9))
w = 0.2
sets = ((-1.5 * w, pp, '#c4c4c4', 'perfectly plastic, sharp corners (S9)'),
        (-0.5 * w, hd, '#7fb2ee', 'with hardening, sharp corners (S9)'),
        (0.5 * w, r2, '#257de0', 'hardening, rounded corners 2 t (S9b)'),
        (1.5 * w, r2c, '#0b3d91', 'hardening, rounded + stronger cold-formed corners (S9c)'))
for off, vals, col, lab in sets:
    ax.bar(x + off, vals, w * 0.92, color=col, label=lab, zorder=2)
for xi, v in zip(x + 1.5 * w, r2c):
    ax.text(xi, v + 0.01, '%.2f' % v, ha='center', fontsize=11, color='#0b3d91', weight='bold')
ax.set_yticks([0.6, 0.7, 0.8, 0.9])
ax.grid(axis='y', color=GRID, zorder=0)
ax.axhline(1, color='#ec4647', lw=1.6, zorder=1)
ax.text(5.5, 1.008, 'test = 1', color='#ec4647', fontsize=13, va='bottom', ha='right')
ax.set_xticks(x)
ax.set_xticklabels(['%s\n%s x %s mm' % (r['tube'], r['b_mm'].rstrip('0').rstrip('.'), r['t_mm']) for r in s9], fontsize=12)
ax.set_ylim(0.6, 1.08)
ax.set_ylabel('Mean crushing force: FE / test', color=INK)
ax.legend(loc='upper left', fontsize=12.5, frameon=False, bbox_to_anchor=(-0.08, -0.13))
fig.text(0.05, 0.95, 'Stronger corners close only part of the gap', fontsize=25, weight='bold', color=INK, va='top')
fig.text(0.05, 0.895, 'that rounded corners open', fontsize=25, weight='bold', color='#257de0', va='top')
fig.text(0.05, 0.84, 'LS-DYNA, 6 square steel tubes crushed 295 mm (tests: Park, Cho & Kim, Materials 2022, CC BY 4.0).\n'
         'Numbers: the S9c model (rounded corners with EN 1993-1-3 corner strength).',
         fontsize=13.5, color=INK2, va='top', linespacing=1.4)
out = os.path.join(CASE, 'figures', 'chart_S9_mean_force.png')
fig.savefig(out)
print('written', out)
