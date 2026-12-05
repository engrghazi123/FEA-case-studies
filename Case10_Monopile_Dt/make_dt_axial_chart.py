# -*- coding: utf-8 -*-
"""Case 10 chart (S8, 2 Dec 2026): axial compression strength of the D = 10 m steel tube against D/t (Abaqus Riks) and the
EN 1993-1-6:2007 value, and the margin over the code in compression and in bending.
Run: python make_dt_axial_chart.py [Case10 folder]
Needs results_dt_axial/dt_results.csv, results_dt/dt_results.csv, results_dt_long/dt_results.csv.
Writes figures/chart_dt_axial.png and results_dt_axial/dt_axial_summary.csv."""
import csv, math, os, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

BASE = sys.argv[1] if len(sys.argv) > 1 else '.'
FIG = os.path.join(BASE, 'figures'); os.makedirs(FIG, exist_ok=True)
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
BLUE, GREY, ORANGE = '#257de0', '#9c9c9c', '#e8710a'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 13, 'axes.edgecolor': '#b0b0b0',
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})

# ---- the same EN 1993-1-6:2007 rule as dt_cylinder.py and make_dt_chart.py ----
R, E = 5000.0, 210000.0
Q_EN = {'A': 40.0, 'C': 16.0}


def fy_of(t):
    for tmax, f in ((16, 355.0), (40, 345.0), (63, 335.0), (80, 325.0), (100, 315.0), (150, 295.0)):
        if t <= tmax + 1e-9:
            return f
    raise ValueError('t > 150 mm')


def en_chi(t, fy, q):
    scr = 0.605 * E * t / R
    dwk = math.sqrt(R / t) * t / Q_EN[q]
    alpha = 0.62 / (1.0 + 1.91 * (dwk / t) ** 1.44)
    lam = math.sqrt(fy / scr)
    lam0, beta = 0.2, 0.6
    lamp = math.sqrt(alpha / (1.0 - beta))
    if lam <= lam0:
        return 1.0
    if lam < lamp:
        return 1.0 - beta * (lam - lam0) / (lamp - lam0)
    return alpha / lam ** 2


def en_nrk_over_npl(dt, q):            # N_Rk / N_pl = chi (uniform compression, N_pl = 2 pi R t f_y)
    t = 2.0 * R / dt
    return en_chi(t, fy_of(t), q)


def load(path):
    out = {}
    for r in csv.DictReader(open(os.path.join(BASE, path))):
        if r['job'].endswith('_R'):     # bending re-runs of the long perfect tubes: kept apart
            continue
        out[(int(r['D_over_t']), r['kind'])] = r
    return out


ax_res = load('results_dt_axial/dt_results.csv')
bs_res = load('results_dt/dt_results.csv')
bl_res = load('results_dt_long/dt_results.csv')
DTS = sorted(set(k[0] for k in ax_res))

# ---- summary table (every number in README section 8 comes from here) ----
rows = []
for dt in DTS:
    p, a, c = (float(ax_res[(dt, k)]['N_max_over_Npl']) for k in ('GMNA', 'A', 'C'))
    ena, enc = float(ax_res[(dt, 'A')]['EN2007_NRk_over_Npl']), float(ax_res[(dt, 'C')]['EN2007_NRk_over_Npl'])
    assert abs(ena - en_nrk_over_npl(dt, 'A')) < 6e-4 and abs(enc - en_nrk_over_npl(dt, 'C')) < 6e-4, dt
    bsa = float(bs_res[(dt, 'A')]['M_max_over_Mpl']) / float(bs_res[(dt, 'A')]['EN2007_MRk_over_Mpl'])
    bsc = float(bs_res[(dt, 'C')]['M_max_over_Mpl']) / float(bs_res[(dt, 'C')]['EN2007_MRk_over_Mpl'])
    bla = float(bl_res[(dt, 'A')]['M_max_over_Mpl']) / float(bl_res[(dt, 'A')]['EN2007_MRk_over_Mpl'])
    blc = float(bl_res[(dt, 'C')]['M_max_over_Mpl']) / float(bl_res[(dt, 'C')]['EN2007_MRk_over_Mpl'])
    rows.append(dict(dt=dt, t=float(ax_res[(dt, 'A')]['t_mm']), fy=float(ax_res[(dt, 'A')]['fy_MPa']),
                     lam=float(ax_res[(dt, 'A')]['lambda_EN']), p=p, a=a, c=c, ena=ena, enc=enc,
                     la=100 * (1 - a / p), lc=100 * (1 - c / p), ra=a / ena, rc=c / enc,
                     bsa=bsa, bsc=bsc, bla=bla, blc=blc))
with open(os.path.join(BASE, 'results_dt_axial', 'dt_axial_summary.csv'), 'w') as out:
    out.write('D_over_t,t_mm,fy_MPa,lambda_EN,FE_perfect,FE_A,FE_C,EN_A,EN_C,loss_A_pct,loss_C_pct,FE_over_EN_A,'
              'FE_over_EN_C,bend_short_FE_over_EN_A,bend_short_FE_over_EN_C,bend_long_FE_over_EN_A,bend_long_FE_over_EN_C\n')
    for r in rows:
        out.write('%d,%.3f,%.0f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.1f,%.1f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f\n' % (
            r['dt'], r['t'], r['fy'], r['lam'], r['p'], r['a'], r['c'], r['ena'], r['enc'], r['la'], r['lc'],
            r['ra'], r['rc'], r['bsa'], r['bsc'], r['bla'], r['blc']))

# ---- figure ----
fig = plt.figure(figsize=(10.8, 13.5), dpi=100)
ax = fig.add_axes([0.10, 0.44, 0.84, 0.31])
bx = fig.add_axes([0.10, 0.10, 0.84, 0.25])

for q, col in (('A', BLUE), ('C', ORANGE)):
    ax.plot(DTS, [en_nrk_over_npl(v, q) for v in DTS], ls='--', lw=2, color=col, zorder=2)
for kind, col, mk, ms in (('GMNA', GREY, 's', 9), ('A', BLUE, 'o', 10), ('C', ORANGE, 'D', 9)):
    ys = [float(ax_res[(dt, kind)]['N_max_over_Npl']) for dt in DTS]
    ax.plot(DTS, ys, '-', lw=2, color=col, zorder=3)
    ax.plot(DTS, ys, mk, ms=ms, color=col, mec='white', mew=2, zorder=4)
r240 = rows[-1]
ax.text(244, r240['p'] + 0.006, 'perfect  %.2f' % r240['p'], color=GREY, fontsize=12.5, fontweight='bold', va='center')
ax.text(244, r240['a'] + 0.004, 'class A  %.2f' % r240['a'], color=BLUE, fontsize=12.5, fontweight='bold', va='center')
ax.text(244, r240['c'] + 0.016, 'class C  %.2f' % r240['c'], color=ORANGE, fontsize=12.5, fontweight='bold', va='center')
ax.text(244, r240['ena'] - 0.004, 'EN A  %.2f' % r240['ena'], color=BLUE, fontsize=12, va='center')
ax.text(244, r240['enc'] - 0.014, 'EN C  %.2f' % r240['enc'], color=ORANGE, fontsize=12, va='center')
r80 = rows[0]
ax.annotate('D/t 80, class C:\nAbaqus %.3f, code %.3f' % (r80['c'], r80['enc']), xy=(80, r80['c']), xytext=(92, 0.70),
            fontsize=12, color=ORANGE, arrowprops=dict(arrowstyle='-', color=ORANGE, lw=1.2))
ax.set_xlim(62, 290); ax.set_ylim(0.6, 1.03)
ax.set_xticks(DTS)
ax.set_xlabel('D/t  (D = 10 m;  wall t = 125 mm at D/t 80 ... 42 mm at D/t 240)', fontsize=13)
ax.set_ylabel('Peak axial force  N / N_pl', fontsize=14)
ax.grid(axis='y', color=GRID); ax.set_axisbelow(True)
ax.set_title('Axial compression: Abaqus (solid lines) and EN 1993-1-6:2007 (dashed)', loc='left',
             fontsize=14.5, fontweight='bold', color=INK)

# lower panel: margin over the code, class C, compression vs bending
xs = DTS
bx.axhline(1.0, color=INK2, lw=1.2, zorder=1)
for key, lab, col, ls, mk in (('bsc', 'bending, L = 2D', GREY, '-', 's'), ('blc', 'bending, L = 4D', INK2, '-', '^'),
                               ('rc', 'compression, L = 2D', ORANGE, '-', 'D')):
    ys = [r[key] for r in rows]
    bx.plot(xs, ys, ls, lw=2.2, color=col, zorder=3)
    bx.plot(xs, ys, mk, ms=9, color=col, mec='white', mew=2, zorder=4)
    bx.text(244, ys[-1] + (0.012 if key == 'bsc' else -0.012 if key == 'blc' else 0.0), '%s' % lab,
            color=col, fontsize=11.5, fontweight='bold', va='center')
for r in rows:
    bx.text(r['dt'] + 6, r['rc'] - 0.012, '%+.1f %%' % (100 * (r['rc'] - 1)), color=ORANGE, fontsize=11.5,
            fontweight='bold', ha='left', va='top')
bx.set_xlim(62, 290); bx.set_ylim(0.92, 1.26)
bx.set_xticks(DTS)
bx.set_xlabel('D/t', fontsize=13)
bx.set_ylabel('Abaqus peak / code value', fontsize=14)
bx.grid(axis='y', color=GRID); bx.set_axisbelow(True)
bx.set_title('Class C dent: how far the Abaqus peak lies above the code value (1.0 = equal)', loc='left',
             fontsize=14.5, fontweight='bold', color=INK)

fig.text(0.04, 0.955, 'In compression, the code is close to', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, 'the simulated strength.', fontsize=25, fontweight='bold', color=BLUE)
fig.text(0.04, 0.845, 'Steel tube, D = 10 m, L = 20 m, axial compression, Abaqus Riks with one weld dent at mid-length\n'
         '(depth from the EN 1993-1-6 tolerance, class A or C). Class C dent: Abaqus equals the code at D/t 80\n'
         '(%+.1f %%) and is %.0f %% above it at D/t 240; in bending the same dents are %.0f-%.0f %% above the code.' % (
             100 * (rows[0]['rc'] - 1), 100 * (rows[-1]['rc'] - 1),
             100 * (min(r['blc'] for r in rows) - 1), 100 * (max(r['bsc'] for r in rows) - 1)),
         fontsize=14, color=INK2)
fig.legend([Line2D([], [], color=GREY, marker='s', ms=9, mec='white', mew=2, lw=2),
            Line2D([], [], color=BLUE, marker='o', ms=10, mec='white', mew=2, lw=2),
            Line2D([], [], color=ORANGE, marker='D', ms=9, mec='white', mew=2, lw=2),
            Line2D([], [], color=INK2, ls='--', lw=2)],
           ['perfect tube', 'weld dent, class A', 'weld dent, class C', 'EN 1993-1-6:2007 (A / C)'],
           loc='upper left', bbox_to_anchor=(0.035, 0.815), ncol=4, frameon=False, fontsize=12, handlelength=2.2,
           columnspacing=1.2)
fig.text(0.04, 0.025, 'N_pl = 2π R t f_y (squash load).  Code value N_Rk = χ N_pl.  S355, f_y by plate thickness (EN 10025-2).  '
         'S4R shells, rigid ends,\nelastic-perfectly plastic.  Static load on a short tube: no pile-driving dynamics, '
         'no soil, no global (column) buckling.', fontsize=11.5, color=INK2)
fig.savefig(os.path.join(FIG, 'chart_dt_axial.png'))
print('written', os.path.join(FIG, 'chart_dt_axial.png'))
