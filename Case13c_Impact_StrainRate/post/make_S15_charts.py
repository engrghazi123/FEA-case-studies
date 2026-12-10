"""Chart for Case 13c (S15): contact force against dent depth, with and without the strain-rate effect.
Python 3 + matplotlib. Usage: python post/make_S15_charts.py  (in the Case13c folder)
Reads results_S15/S15_curves.csv (written from the binout files, see post/post_S15_curves.py) and
results_S15/S15_results.csv; writes figures/chart_S15_force_dent.png"""
import csv, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(CASE, 'figures')
os.makedirs(OUT, exist_ok=True)
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
BLUE, LBLUE, GREY, RED = '#1f62b0', '#6aa6e8', '#9c9c9c', '#ec4647'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 15, 'axes.edgecolor': '#b0b0b0',
                     'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.spines.top': False, 'axes.spines.right': False})
cur = {}
for r in csv.DictReader(open(os.path.join(CASE, 'results_S15', 'S15_curves.csv'))):
    c = cur.setdefault(r['run'], ([], [], []))
    c[0].append(float(r['time_s'])); c[1].append(float(r['dent_mm'])); c[2].append(float(r['contact_force_MN']))


def loading(job):
    """the part of the curve up to the deepest dent (the unloading branch is left out for clarity)"""
    t, d, f = cur[job]
    k = d.index(max(d))
    return d[:k + 1], f[:k + 1]


fig, axs = plt.subplots(2, 1, figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.12, right=0.95, top=0.80, bottom=0.14, hspace=0.42)
PANELS = [(axs[0], '11 MJ: 5500 t ship at 2 m/s', 937, 1150, 26,
           [('IMP_BOW_11MJ', GREY, 'no strain rate (Case 13)', 1006, None),
            ('IMP_BOW_11MJ_C3200', LBLUE, 'strain rate, C = 3200 1/s', 987, -1.9),
            ('IMP_BOW_11MJ_C40', BLUE, 'strain rate, C = 40.4 1/s', 966, -4.0)]),
          (axs[1], '24.75 MJ: 5500 t ship at 3 m/s', 1620, 1750, 34,
           [('IMP_BOW_25MJ', GREY, 'no strain rate (Case 13)', 1486, None),
            ('IMP_BOW_25MJ_C3200', LBLUE, 'strain rate, C = 3200 1/s', 1438, -3.2)])]
for ax, title, dnv, xmax, ymax, lines in PANELS:
    for job, col, lab, dent, ch in lines:
        d, f = loading(job)
        txt = '%s: deepest dent %d mm' % (lab, dent) + ('' if ch is None else ' (%+.1f %%)' % ch)
        ax.plot(d, f, color=col, lw=3.0, label=txt, zorder=3)
        ax.plot([d[-1]], [f[-1]], 'o', ms=9, color=col, mec='white', mew=1.5, zorder=4)
    ax.axvline(dnv, color=RED, ls='--', lw=1.4, zorder=1)
    ax.text(dnv - 12, 1.0, 'DNV-RP-C204\ndent %d mm' % dnv, color=RED, fontsize=12.5, ha='right', va='bottom')
    ax.set_title(title, loc='left', fontsize=16, fontweight='bold', color=INK)
    ax.set_xlim(0, xmax); ax.set_ylim(0, ymax)
    ax.set_xlabel('Dent depth (mm)', fontsize=14); ax.set_ylabel('Contact force (MN)', fontsize=14)
    ax.grid(color=GRID, zorder=0); ax.set_axisbelow(True)
    ax.legend(loc='upper left', frameon=False, fontsize=12.5)
fig.text(0.04, 0.955, 'Ship impact on a monopile:', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, 'strain rate makes the dent 2-4 % smaller.', fontsize=25, fontweight='bold', color=BLUE)
fig.text(0.04, 0.85, 'IEA 15 MW monopile (D 10 m, wall 43.5 mm at the impact), rigid bow plate (B = 0.5 D) at the waterline.\n'
         'LS-DYNA, Cowper-Symonds strain rate (P = 5). Curves up to the deepest dent (dot).',
         fontsize=13, color=INK2, linespacing=1.45)
fig.text(0.04, 0.06, 'Peak force 1-3 % higher with strain rate. The impact is slow for the steel (2-3 m/s against a 10 m tube),\n'
         'so the strain rates stay low. Energy ratio 0.983-1.000, hourglass energy 0.2-0.3 % of internal energy.',
         fontsize=12.5, color=INK2, linespacing=1.45)
fig.savefig(os.path.join(OUT, 'chart_S15_force_dent.png'))
print('written', os.path.join(OUT, 'chart_S15_force_dent.png'))
