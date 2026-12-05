# -*- coding: utf-8 -*-
"""Case 14 - second check: Abaqus K along the crack front against the original 3D finite-element results of
Newman & Raju, NASA TP-1578 (1979), Table I (c/b = 0.2, c/h = 0.2, nu = 0.3 - the same plate proportions as here).
Table I values were typed in from the report (public domain, US Government work): nasa_tp1578_table1.csv.
Normalised factor F = K / (S sqrt(pi a / Q)), Q = 1 + 1.464 (a/c)^1.65, at 2 phi / pi = 0, 0.125, ..., 1.
Writes results_crack3d/nasa_tp1578_comparison.csv and figures/chart_sc_nasa_fe.png.
Run:  python compare_nasa_tp1578.py   (normal Python with matplotlib)"""
import csv
import math
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

T, S = 20.0, 100.0
PTS = [0, 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 0.875, 1.0]
rows = list(csv.DictReader(open(os.path.join('results_crack3d', 'front_results.csv'))))
nasa = list(csv.DictReader(open('nasa_tp1578_table1.csv')))


def interp(xs, ys, x):
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            w = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + w * (ys[i + 1] - ys[i])
    return ys[-1] if x >= xs[-1] else ys[0]


out, curves = [], {}
for n in nasa:
    ac, at, load = float(n['a_over_c']), float(n['a_over_t']), n['load']
    job = 'SC_ac%03d_at%03d_f' % (round(ac * 100), round(at * 100))
    rr = sorted([r for r in rows if r['job'] == job], key=lambda r: float(r['phi_deg']))
    norm = S * math.sqrt(math.pi * at * T / (1 + 1.464 * ac ** 1.65))
    xs = [float(r['phi_deg']) / 90.0 for r in rr]
    fe = [float(r['K1_' + load]) / norm for r in rr]
    nr = [float(r['K_NR_' + load]) / norm for r in rr]
    fn = [float(n['F_%g' % p]) for p in PTS]
    pk = max(abs(v) for v in fn)
    for p, f_n in zip(PTS, fn):
        f_a, f_e = interp(xs, fe, p), interp(xs, nr, p)
        out.append([load, ac, at, p, f_n, round(f_a, 4), round(f_e, 4), round(100 * (f_a - f_n) / pk, 2),
                    round(100 * (f_e - f_n) / pk, 2)])
    curves[(load, ac, at)] = (xs, fe, nr, fn)
with open(os.path.join('results_crack3d', 'nasa_tp1578_comparison.csv'), 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['load', 'a_over_c', 'a_over_t', 'two_phi_over_pi', 'F_NASA_FE_1979', 'F_Abaqus', 'F_Newman_Raju_eq',
                'Abaqus_minus_NASA_pct_of_peak', 'NReq_minus_NASA_pct_of_peak'])
    w.writerows(out)

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9.5, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.grid': True, 'grid.color': '#dddddd', 'grid.linewidth': 0.6})
fig, axs = plt.subplots(2, 4, figsize=(13, 6.4), sharex=True)
shapes = [(0.2, 0.2), (0.2, 0.8), (1.0, 0.2), (1.0, 0.8)]
for i, load in enumerate(('tension', 'bending')):
    for j, (ac, at) in enumerate(shapes):
        ax = axs[i, j]
        xs, fe, nr, fn = curves[(load, ac, at)]
        ax.plot(xs, fe, color='#2a6fdb', lw=2, label='Abaqus (this case, fine mesh)')
        ax.plot(xs, nr, color='#e8833a', lw=1.6, ls='--', label='Newman-Raju equation (1981)')
        ax.plot(PTS, fn, 'o', color='#c23b6b', ms=5, label='NASA 3D FE results (TP-1578, 1979)')
        ax.set_title('%s, a/c %.1f, a/t %.1f' % (load, ac, at), fontsize=9.5)
        ax.axhline(0, color='#8a8a8a', lw=0.7)
        if i == 1:
            ax.set_xlabel(r'$2\phi/\pi$  (0 = plate surface, 1 = deepest point)')
        if j == 0:
            ax.set_ylabel(r'$F = K / (S\sqrt{\pi a/Q})$')
h, l = axs[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc='lower center', ncol=3, frameon=False, fontsize=9.5)
fig.suptitle('Second check: Abaqus against the original NASA finite-element results (same plate proportions)', fontsize=11.5)
fig.tight_layout(rect=(0, 0.05, 1, 0.95))
fig.savefig(os.path.join('figures', 'chart_sc_nasa_fe.png'), dpi=180)
print('written: results_crack3d/nasa_tp1578_comparison.csv, figures/chart_sc_nasa_fe.png')
