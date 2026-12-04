"""Charts for Case 03 (IEA 15 MW tower, nonlinear buckling). Python 3 + matplotlib.
Usage: python make_iea_charts.py <results_step2 folder> <output folder>"""
import csv, os, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

src, out = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else '.')
os.makedirs(out, exist_ok=True)
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
BLUE, GREY, RED, ORANGE = '#257de0', '#9c9c9c', '#ec4647', '#e08a25'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 15, 'axes.edgecolor': '#b0b0b0',
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})
NEED = 1.35 * 1.1
M = '−'


def curve(job):
    r = list(csv.DictReader(open(os.path.join(src, 'curve_%s.csv' % job))))
    return [float(x['U1_top_mm']) / 1000 for x in r], [float(x['LPF']) for x in r]


runs = [('GMNA', 'No dent (GMNA)', INK),
        ('GMNIA_M1_pA', 'Dent class A (best)', BLUE),
        ('GMNIA_S08_pA', 'Class A dent at z = 106 m', '#7fb2ee'),
        ('GMNIA_M1_pB', 'Dent class B', ORANGE),
        ('GMNIA_M1_pC', 'Dent class C', RED)]
peak = {j: max(curve(j)[1]) for j in ['GMNA', 'MNA', 'GMNIA_M1_pA', 'GMNIA_M1_mA', 'GMNIA_M1_pB', 'GMNIA_M1_pC', 'GMNIA_S08_pA']}

# ---------- Chart 1: load-deflection curves ----------
fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.12, right=0.70, top=0.80, bottom=0.12)
ax.axhline(NEED, color=INK2, lw=1.5, ls=(0, (6, 4)))
ax.text(0.05, NEED + 0.03, 'needed: 1.35 × 1.1 = 1.485', fontsize=14, color=INK2)
for job, lab, col in runs:
    u, l = curve(job)
    ax.plot(u, l, color=col, lw=2.6)
    ax.plot(u[-1], l[-1], 'o', color=col, ms=9, mec='white', mew=2)
ys = {'GMNA': 1.50, 'GMNIA_M1_pA': 1.36, 'GMNIA_S08_pA': 1.28, 'GMNIA_M1_pB': 1.19, 'GMNIA_M1_pC': 1.06}
for job, lab, col in runs:
    ax.annotate('%s\n%.3f' % (lab, peak[job]), xy=(curve(job)[0][-1], peak[job]), xytext=(2.45, ys[job]),
                textcoords='data', fontsize=13.5, color=INK, va='center', annotation_clip=False,
                arrowprops=dict(arrowstyle='-', color=col, lw=1.2))
ax.set_xlim(0, 2.4)
ax.set_ylim(0, 1.65)
ax.set_xlabel('Sideways deflection of the tower top (m)', fontsize=16)
ax.set_ylabel('Load factor  (1.0 = the characteristic load case)', fontsize=16)
ax.grid(axis='y', color=GRID)
ax.set_axisbelow(True)
fig.text(0.04, 0.955, 'IEA 15 MW tower: a dent decides the result', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.905, 'Abaqus shell model, 294 000 elements, Riks arc-length, steel f$_y$ = 345 MPa.\n'
         'Dents scaled to EN 1993-1-6 fabrication classes A / B / C.', fontsize=15, color=INK2)
fig.text(0.04, 0.035, 'Simplified load case built from published maxima (peak thrust + moment that gives the maximum\n'
         'base moment of 415 MNm). Not a full design load set. Plastic limit without buckling (MNA): %.2f.' % peak['MNA'],
         fontsize=12.5, color=INK2)
fig.savefig(os.path.join(out, 'chart_iea_load_deflection.png'))
plt.close(fig)

# ---------- Chart 2: scorecard ----------
rows = [('Plastic limit, no buckling (MNA)', 'MNA', GREY),
        ('Perfect tower (GMNA)', 'GMNA', INK),
        ('Dent class A', 'GMNIA_M1_pA', BLUE),
        ('Dent class A, flipped', 'GMNIA_M1_mA', BLUE),
        ('Dent class A at z = 106 m', 'GMNIA_S08_pA', BLUE),
        ('Dent class B', 'GMNIA_M1_pB', ORANGE),
        ('Dent class C', 'GMNIA_M1_pC', RED)]
fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.40, right=0.95, top=0.80, bottom=0.14)
yy = list(range(len(rows)))[::-1]
g = peak['GMNA']
for y, (lab, job, col) in zip(yy, rows):
    v = peak[job]
    ax.barh(y, v, height=0.58, color=col, zorder=3)
    txt = '%.3f' % v
    if job.startswith('GMNIA'):
        txt += '   (%s%.0f %%)' % (M, 100 * (1 - v / g))
    ax.text(v - 0.04, y, txt, ha='right', va='center', color='white', fontsize=15, fontweight='bold', zorder=4)
ax.axvline(NEED, color=INK2, lw=1.5, ls=(0, (6, 4)), zorder=5)
ax.set_ylim(-0.6, len(rows) - 0.1)
ax.text(NEED + 0.03, len(rows) - 0.45, 'needed 1.485', fontsize=13, color=INK2, va='center')
ax.set_yticks(yy)
ax.set_yticklabels([r[0] for r in rows], fontsize=15)
ax.tick_params(axis='y', length=0)
ax.spines['left'].set_visible(False)
ax.set_xlim(0, 2.6)
ax.set_xlabel('Peak load factor', fontsize=16)
ax.grid(axis='x', color=GRID)
ax.set_axisbelow(True)
fig.text(0.04, 0.955, 'Without a dent it passes by 0.07 %.', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.915, 'With the smallest code dent, it does not.', fontsize=25, fontweight='bold', color=RED)
fig.text(0.04, 0.865, 'Peak load factor of the IEA 15 MW tower for 7 nonlinear analyses (Abaqus).\n'
         'Percentages: drop compared with the perfect tower.', fontsize=15, color=INK2)
fig.text(0.04, 0.035, 'Simplified, deliberately severe load case (peak operating thrust combined with the storm base\n'
         'moment). It shows how much the dent assumption matters; it is NOT a verdict on the IEA design.',
         fontsize=12.5, color=INK2)
fig.savefig(os.path.join(out, 'chart_iea_scorecard.png'))
plt.close(fig)
for k, v in peak.items():
    print('%-14s %.4f' % (k, v))
