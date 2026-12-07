"""Case 10b (S11) - draws two charts in figures/:
  chart_S11_peak_vs_dt.png   peak axial force / squash load against D/t: LS-DYNA (markers), Abaqus Case 10 (lines),
                             EN 1993-1-6:2007 for classes A and C (dashed)
  chart_S11_curves.png       force against shortening, LS-DYNA and Abaqus, D/t 80 / 160 / 240, perfect and class C
Run from the case folder after post/post_S11.py:   python post/make_S11_charts.py   (numpy, matplotlib)"""
import csv, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(CASE, 'results_S11')
ABQ = os.path.join(CASE, 'abaqus_case10')
FIG = os.path.join(CASE, 'figures')
INK, INK2 = '#191919', '#666666'
COL = {'GMNA': '#191919', 'A': '#257de0', 'C': '#f08c00'}
NAME = {'GMNA': 'perfect', 'A': 'dent class A', 'C': 'dent class C'}
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 14, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2})
rows = list(csv.DictReader(open(os.path.join(RES, 'S11_results.csv'))))

fig, a = plt.subplots(figsize=(10, 6.5))
for k in ('GMNA', 'A', 'C'):
    rr = sorted([r for r in rows if r['kind'] == k], key=lambda r: int(r['D_over_t']))
    x = [int(r['D_over_t']) for r in rr]
    a.plot(x, [float(r['Abaqus_Nmax_Npl']) for r in rr], color=COL[k], lw=2, label='Abaqus (Case 10), %s' % NAME[k])
    a.scatter(x, [float(r['LSDYNA_Nmax_Npl']) for r in rr], s=110, facecolor='white', edgecolor=COL[k], lw=2.2,
              zorder=3, label='LS-DYNA, %s' % NAME[k])
    if k != 'GMNA':
        a.plot(x, [float(r['EN2007_NRk_Npl']) for r in rr], color=COL[k], lw=1.5, ls='--', label='EN 1993-1-6:2007, class %s' % k)
a.set_xlabel('D / t'); a.set_ylabel('peak axial force / squash load'); a.set_xticks([80, 120, 160, 200, 240])
a.set_ylim(0.6, 1.03); a.grid(color='#e6e6e6')
a.legend(frameon=False, fontsize=11, loc='lower left', ncol=1)
a.set_title('Case 10b - axial compression of a 10 m tube: LS-DYNA against Abaqus\n(the two solvers agree within -0.1 % to +1.1 %)',
            loc='left', color=INK, fontsize=14)
fig.tight_layout(); os.makedirs(FIG, exist_ok=True)
fig.savefig(os.path.join(FIG, 'chart_S11_peak_vs_dt.png'), dpi=150); plt.close(fig)

fig, ax = plt.subplots(1, 3, figsize=(16, 5.6), sharey=True)
for a, dt in zip(ax, (80, 160, 240)):
    for k in ('GMNA', 'C'):
        job = 'DT%03d_%s_AX' % (dt, k)
        h = np.genfromtxt(os.path.join(RES, job + '_curve.csv'), delimiter=',', names=True)
        c = np.genfromtxt(os.path.join(ABQ, 'curve_%s.csv' % job), delimiter=',', names=True)
        a.plot(np.abs(c['U2_top_mm']), c['N_over_Npl'], color=COL[k], lw=4, alpha=0.35, label='Abaqus, %s' % NAME[k])
        a.plot(h['shortening_mm'], h['N_over_Npl'], color=COL[k], lw=1.6, label='LS-DYNA, %s' % NAME[k])
    a.set_xlim(0, 70); a.set_ylim(0, 1.05); a.grid(color='#e6e6e6')
    a.set_title('D/t %d' % dt, loc='left', color=INK); a.set_xlabel('shortening of the tube (mm)')
ax[0].set_ylabel('axial force / squash load')
h, l = ax[0].get_legend_handles_labels()
fig.legend(h, l, loc='lower center', ncol=4, frameon=False, fontsize=12)
fig.suptitle('Case 10b - force against shortening: LS-DYNA (thin line) on top of Abaqus (wide pale line)', x=0.01, ha='left', color=INK)
fig.tight_layout(rect=(0, 0.07, 1, 1))
fig.savefig(os.path.join(FIG, 'chart_S11_curves.png'), dpi=150)
print('saved')
