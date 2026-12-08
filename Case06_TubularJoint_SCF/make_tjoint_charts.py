# -*- coding: utf-8 -*-
"""Case 06 charts: FE hot-spot SCF against Efthymiou, and the extrapolation picture for joint J2.
Run: python make_tjoint_charts.py  (needs results_tjoint/hotspot_scf.csv, tjoint_paths.csv, tjoint_summary.csv)"""
import csv, math, os, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
BASE = sys.argv[1] if len(sys.argv) > 1 else '.'
RES = os.path.join(BASE, 'results_tjoint'); FIG = os.path.join(BASE, 'figures'); os.makedirs(FIG, exist_ok=True)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11, 'axes.edgecolor': '#BBBBBB',
                     'axes.labelcolor': '#191919', 'xtick.color': '#666666', 'ytick.color': '#666666'})
INK, MUTED = '#191919', '#666666'
COL = {'chord_saddle': '#257de0', 'chord_crown': '#f47230', 'brace_saddle': '#00b894', 'brace_crown': '#f2a600'}
MRK = {'chord_saddle': 'o', 'chord_crown': 's', 'brace_saddle': '^', 'brace_crown': 'D'}
NAME = {'chord_saddle': 'chord saddle', 'chord_crown': 'chord crown', 'brace_saddle': 'brace saddle', 'brace_crown': 'brace crown'}
hs = list(csv.DictReader(open(os.path.join(RES, 'hotspot_scf.csv'))))
LOADS = {'AXIAL': hs,
         'IPB': list(csv.DictReader(open(os.path.join(BASE, 'results_tjoint_IPB', 'hotspot_scf.csv')))),
         'OPB': list(csv.DictReader(open(os.path.join(BASE, 'results_tjoint_OPB', 'hotspot_scf.csv'))))}
# (load, location, label, colour, marker) - only locations the Efthymiou equations give for that load
SER = {'chord': [('AXIAL', 'chord_saddle', 'axial load, saddle', '#257de0', 'o'),
                 ('AXIAL', 'chord_crown', 'axial load, crown', '#257de0', 's'),
                 ('IPB', 'chord_crown', 'in-plane bending, crown', '#f47230', 'D'),
                 ('OPB', 'chord_saddle', 'out-of-plane bending, saddle', '#00b894', '^')],
       'brace': [('AXIAL', 'brace_saddle', 'axial load, saddle', '#257de0', 'o'),
                 ('AXIAL', 'brace_crown', 'axial load, crown', '#257de0', 's'),
                 ('IPB', 'brace_crown', 'in-plane bending, crown', '#f47230', 'D'),
                 ('OPB', 'brace_saddle', 'out-of-plane bending, saddle', '#00b894', '^')]}

# ---- chart 1: FE vs Efthymiou, three load types ----
fig, axs = plt.subplots(1, 2, figsize=(13.5, 8.6))
for ax, side, lim, title in ((axs[0], 'chord', 18, 'Chord side (where the crack usually starts)'),
                             (axs[1], 'brace', 36, 'Brace side')):
    x = np.linspace(0, lim, 50)
    ax.fill_between(x, 0.8 * x, 1.2 * x, color='#EEEEEE', lw=0, zorder=0)
    ax.plot(x, x, color='#999999', lw=1.2, zorder=1)
    for load, loc, lab, col, mk in SER[side]:
        ef = np.array([float(r[loc + '_Eft']) for r in LOADS[load]]); fe = np.array([float(r[loc + '_A']) for r in LOADS[load]])
        rat = fe / ef
        face = col if not (load == 'AXIAL' and loc.endswith('crown')) else 'white'
        ax.scatter(ef, fe, s=64, marker=mk, facecolor=face, edgecolor=col, linewidth=1.6, zorder=3,
                   label='%s: %.2f (%.2f to %.2f)' % (lab, rat.mean(), rat.min(), rat.max()))
    ax.set_xlim(0, lim); ax.set_ylim(0, lim * (1.12 if side == 'chord' else 1.0))
    ax.set_xlabel('SCF from the Efthymiou equations (DNV-RP-C203)')
    ax.set_ylabel('SCF from the FE model (hot-spot stress / nominal stress)')
    ax.set_title(title, loc='left', fontsize=12, color=INK)
    ax.grid(color='#EEEEEE'); ax.set_axisbelow(True)
    leg = ax.legend(loc='upper left', bbox_to_anchor=(0.0, -0.13), frameon=False, fontsize=9.5, title='FE / Efthymiou: mean (range)', title_fontsize=9.5)
    leg._legend_box.align = 'left'
    for s_ in ('top', 'right'): ax.spines[s_].set_visible(False)
fig.suptitle('Tubular T-joint, 9 joint shapes x 3 load types (pull, in-plane and out-of-plane bending of the brace), shell model in Abaqus',
             x=0.05, y=0.985, ha='left', fontsize=13, color=INK)
fig.text(0.05, 0.005, 'Hot-spot stress: straight line through the read-out points of DNV-RP-C203 4.2, extended to the line where the two shell '
         'mid-surfaces meet (IIW advice for shell models without a weld).\nGrey band: +-20 % of the equations. The brace side is too high in a '
         'shell model (no weld, brace joined to the middle of the chord wall); a solid model with the weld is needed there.',
         fontsize=9, color=MUTED)
fig.tight_layout(rect=(0, 0.07, 1, 0.955))
fig.subplots_adjust(bottom=0.30)
fig.savefig(os.path.join(FIG, 'chart_tjoint_scf_vs_efthymiou.png'), dpi=160)

# ---- chart 2: how the hot-spot stress is found (J2, chord saddle) ----
summ = {r['joint']: r for r in csv.DictReader(open(os.path.join(RES, 'tjoint_summary.csv')))}
j = 'J2_b06_g12_t05'; r = summ[j]
D, T, d, t = float(r['D_mm']), float(r['T_mm']), float(r['d_mm']), float(r['t_mm'])
Rm, rm = (D - T) / 2, (d - t) / 2
a, b = 0.2 * math.sqrt(rm * t), math.pi * Rm / 36
pts = sorted((float(x['s_mm']), float(x['s1_outer_MPa'])) for x in csv.DictReader(open(os.path.join(RES, 'tjoint_paths.csv')))
             if x['joint'] == j and x['line'] == 'chord_saddle')
xs = np.array([p[0] for p in pts]); ys = np.array([p[1] for p in pts]) / 100.0
def val(s):
    # same read-out rule as hotspot.py (value_at), so the chart gives the same SCF as the tables
    w = max(0.5 * (xs[1:] - xs[:-1]).mean() * 3.0, 1.0) if len(xs) > 3 else 5.0
    m = np.abs(xs - s) <= w
    while m.sum() < 3 and w < 200:
        w *= 1.5; m = np.abs(xs - s) <= w
    c = np.polyfit(xs[m], ys[m], 1); return np.polyval(c, s)
sa, sb = val(a), val(b); hsv = sa + (sa - sb) * a / (b - a)
fig, ax = plt.subplots(figsize=(9, 5.6))
m = xs < 250
ax.scatter(xs[m], ys[m], s=14, color='#257de0', alpha=0.6, label='FE: largest principal stress, outer surface (both saddles)', zorder=2)
xx = np.array([0, b * 1.15]); ax.plot(xx, sa + (sa - sb) / (a - b) * (xx - a), color=INK, lw=1.6, zorder=3, label='straight line through a and b')
ax.scatter([a, b], [sa, sb], s=80, color='white', edgecolor=INK, linewidth=2, zorder=4)
ax.scatter([0], [hsv], s=90, color='#ec4647', edgecolor='white', linewidth=2, zorder=5)
ax.annotate('a = 0.2 sqrt(r t)\n= %.0f mm' % a, (a, sa), xytext=(a + 45, sa + 0.3), fontsize=10, color=INK, arrowprops=dict(arrowstyle='-', color=MUTED))
ax.annotate('b = 5 deg of the chord\n= %.0f mm' % b, (b, sb), xytext=(b + 40, sb + 0.2), fontsize=10, color=INK, arrowprops=dict(arrowstyle='-', color=MUTED))
ax.annotate('hot spot (extended to the shell line): SCF = %.2f\nEfthymiou equation: %.2f' % (hsv, float(r['Eft_chord_saddle'])), (0, hsv), xytext=(40, hsv + 0.6),
            fontsize=11, color=INK, arrowprops=dict(arrowstyle='-', color=MUTED))
ax.axhline(1.0, color='#BBBBBB', lw=1, ls='--'); ax.text(240, 1.08, 'nominal brace stress', color=MUTED, ha='right', fontsize=9)
ax.set_xlim(-5, 250); ax.set_ylim(0, max(ys[m]) * 1.25)
ax.set_xlabel('distance from the brace, around the chord at the saddle (mm)')
ax.set_ylabel('stress / nominal brace stress')
ax.set_title('How the hot-spot stress is found - joint J2 (beta 0.6, gamma 12, tau 0.5), chord saddle', loc='left', fontsize=12, color=INK)
for s in ('top', 'right'): ax.spines[s].set_visible(False)
ax.grid(color='#EEEEEE'); ax.set_axisbelow(True); ax.legend(frameon=False, loc='center right', bbox_to_anchor=(1.0, 0.3))
fig.tight_layout(); fig.savefig(os.path.join(FIG, 'chart_tjoint_hotspot_method.png'), dpi=160)
print('hot spot J2 chord saddle', hsv, 'a', a, 'b', b)
