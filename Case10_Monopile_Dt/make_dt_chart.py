# -*- coding: utf-8 -*-
"""Case 10 chart: bending strength of a D = 10 m steel tube against D/t (Abaqus Riks) and the EN 1993-1-6:2007 value.
Run: python make_dt_chart.py [Case10 folder]
Needs results_dt/dt_results.csv, results_dt/curve_<job>.csv and results_dt_LBA/dt_lba.csv.
Writes figures/chart_dt_strength.png and results_dt/dt_summary.csv."""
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

# ---- the same EN 1993-1-6:2007 rule as dt_cylinder.py (kept here so the chart can draw a continuous curve) ----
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


def en_mrk_over_mpl(dt, q):
    t = 2.0 * R / dt
    return en_chi(t, fy_of(t), q) * math.pi / 4.0     # chi f_y pi R^2 t / (4 R^2 t f_y)


rows = list(csv.DictReader(open(os.path.join(BASE, 'results_dt', 'dt_results.csv'))))
res = dict(((int(r['D_over_t']), r['kind']), r) for r in rows)
lba = dict((int(r['D_over_t']), r) for r in csv.DictReader(open(os.path.join(BASE, 'results_dt_LBA', 'dt_lba.csv'))))
DTS = sorted(set(k[0] for k in res))

# ---- summary table (every number in the README comes from here) ----
out = open(os.path.join(BASE, 'results_dt', 'dt_summary.csv'), 'w')
out.write('D_over_t,t_mm,fy_MPa,lambda_LBA,FE_perfect,FE_A,FE_C,EN_A,EN_C,loss_A_pct,loss_C_pct,'
          'FE_over_EN_A,FE_over_EN_C,FE_over_chiMpl_A,FE_over_chiMpl_C\n')
for dt in DTS:
    p, a, c = (float(res[(dt, k)]['M_max_over_Mpl']) for k in ('GMNA', 'A', 'C'))
    ena, enc = float(res[(dt, 'A')]['EN2007_MRk_over_Mpl']), float(res[(dt, 'C')]['EN2007_MRk_over_Mpl'])
    # check: the value in the run file equals the rule in this script
    assert abs(ena - en_mrk_over_mpl(dt, 'A')) < 6e-4 and abs(enc - en_mrk_over_mpl(dt, 'C')) < 6e-4, dt
    cha, chc = float(res[(dt, 'A')]['chi_EN']), float(res[(dt, 'C')]['chi_EN'])
    out.write('%d,%.3f,%.0f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.1f,%.1f,%.3f,%.3f,%.3f,%.3f\n' % (
        dt, float(res[(dt, 'A')]['t_mm']), float(res[(dt, 'A')]['fy_MPa']), float(lba[dt]['slenderness_moment']),
        p, a, c, ena, enc, 100 * (1 - a / p), 100 * (1 - c / p), a / ena, c / enc, a / cha, c / chc))
out.close()

# ---- figure ----
fig = plt.figure(figsize=(10.8, 13.5), dpi=100)
ax = fig.add_axes([0.10, 0.415, 0.84, 0.335])
bx = fig.add_axes([0.10, 0.095, 0.84, 0.235])

for q, col in (('A', BLUE), ('C', ORANGE)):     # EN value at the 5 studied D/t (f_y steps with t, so no smooth curve)
    ax.plot(DTS, [en_mrk_over_mpl(v, q) for v in DTS], ls='--', lw=2, color=col, zorder=2)
for kind, col, mk, ms in (('GMNA', GREY, 's', 9), ('A', BLUE, 'o', 10), ('C', ORANGE, 'D', 9)):
    ys = [float(res[(dt, kind)]['M_max_over_Mpl']) for dt in DTS]
    ax.plot(DTS, ys, '-', lw=2, color=col, zorder=3)
    ax.plot(DTS, ys, mk, ms=ms, color=col, mec='white', mew=2, zorder=4)
# direct labels at the right end
lab = {'GMNA': ('perfect tube', GREY), 'A': ('class A', BLUE), 'C': ('class C', ORANGE)}
dy = {'GMNA': 0.0, 'A': 0.0, 'C': 0.014}
for kind in ('GMNA', 'A', 'C'):
    y = float(res[(240, kind)]['M_max_over_Mpl'])
    ax.text(244, y + dy[kind], '%s  %.2f' % (lab[kind][0], y), color=lab[kind][1], fontsize=12.5, fontweight='bold', va='center')
for q, col in (('A', BLUE), ('C', ORANGE)):
    y = en_mrk_over_mpl(240, q)
    ax.text(244, y - (0.014 if q == 'A' else 0.0), 'EN %s  %.2f' % (q, y), color=col, fontsize=12, va='center')
y80 = {k: float(res[(80, k)]['M_max_over_Mpl']) for k in ('GMNA', 'A', 'C')}
ax.text(76, y80['GMNA'] + 0.012, '%.2f' % y80['GMNA'], color=INK2, fontsize=12, ha='right', va='bottom')
ax.text(76, y80['A'], '%.2f' % y80['A'], color=BLUE, fontsize=12, fontweight='bold', ha='right', va='center')
ax.text(76, y80['C'] - 0.012, '%.2f' % y80['C'], color=ORANGE, fontsize=12, fontweight='bold', ha='right', va='top')
ax.set_xlim(62, 290); ax.set_ylim(0.45, 1.0)
ax.set_xticks(DTS)
ax.set_xlabel('D/t  (D = 10 m;  wall t = 125 mm at D/t 80 ... 42 mm at D/t 240)', fontsize=13)
ax.set_ylabel('Peak moment  M / M_pl', fontsize=14)
ax.grid(axis='y', color=GRID); ax.set_axisbelow(True)
ax.set_title('Peak bending moment: Abaqus (solid lines) and EN 1993-1-6:2007 (dashed)', loc='left',
             fontsize=14.5, fontweight='bold', color=INK)

# lower panel: moment - rotation at D/t 160
for kind, col, ls in (('GMNA', GREY, '-'), ('A', BLUE, '-'), ('C', ORANGE, '-')):
    cr = list(csv.DictReader(open(os.path.join(BASE, 'results_dt', 'curve_DT160_%s.csv' % kind))))
    th = [1000.0 * float(r['UR3_top_rad']) for r in cr]
    m = [float(r['M_over_Mpl']) for r in cr]
    bx.plot(th, m, ls, lw=2.2, color=col)
    i = max(range(len(m)), key=lambda k: m[k])
    bx.plot(th[i], m[i], 'o', ms=8, color=col, mec='white', mew=2, zorder=4)
    lx, ly = {'GMNA': (th[i] + 0.35, m[i] + 0.01), 'A': (8.2, 0.745), 'C': (8.0, 0.655)}[kind]
    bx.text(lx, ly, 'peak %.2f' % m[i], color=col, fontsize=12, fontweight='bold', va='bottom')
bx.set_xlim(0, 16); bx.set_ylim(0, 1.0)
bx.set_xlabel('Rotation of the top end  (mrad)', fontsize=13)
bx.set_ylabel('M / M_pl', fontsize=14)
bx.grid(axis='y', color=GRID); bx.set_axisbelow(True)
bx.set_title('D/t = 160: the moment drops after the peak (the wall buckles at the weld)', loc='left',
             fontsize=14.5, fontweight='bold', color=INK)

fig.text(0.04, 0.955, 'Thinner walls lose strength,', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, 'and weld dents cost more.', fontsize=25, fontweight='bold', color=BLUE)
pc = [float(res[(d, 'C')]['M_max_over_Mpl']) / float(res[(d, 'GMNA')]['M_max_over_Mpl']) for d in (80, 240)]
fig.text(0.04, 0.83, 'Steel tube, D = 10 m, L = 20 m, pure bending, Abaqus Riks with one weld dent at mid-length\n'
         '(depth from the EN 1993-1-6 tolerance, class A or C). Class C dent: %.0f %% lower than the perfect tube\n'
         'at D/t 80, %.0f %% lower at D/t 240.' % (100 * (1 - pc[0]), 100 * (1 - pc[1])), fontsize=14, color=INK2)
fig.legend([Line2D([], [], color=GREY, marker='s', ms=9, mec='white', mew=2, lw=2),
            Line2D([], [], color=BLUE, marker='o', ms=10, mec='white', mew=2, lw=2),
            Line2D([], [], color=ORANGE, marker='D', ms=9, mec='white', mew=2, lw=2),
            Line2D([], [], color=INK2, ls='--', lw=2)],
           ['perfect tube', 'weld dent, class A', 'weld dent, class C', 'EN 1993-1-6:2007 (A / C)'],
           loc='upper left', bbox_to_anchor=(0.035, 0.80), ncol=4, frameon=False, fontsize=12, handlelength=2.2,
           columnspacing=1.2)
fig.text(0.04, 0.025, 'M_pl = 4 R² t f_y.  S355 with f_y by plate thickness (EN 10025-2).  S4R shells, ends rigid, '
         'elastic-perfectly plastic.\nEN value = χ f_y π R² t (first yield of the extreme fibre), so it is about 21 % '
         'below a plastic moment by its definition.', fontsize=11.5, color=INK2)
fig.savefig(os.path.join(FIG, 'chart_dt_strength.png'))
print('written', os.path.join(FIG, 'chart_dt_strength.png'))
