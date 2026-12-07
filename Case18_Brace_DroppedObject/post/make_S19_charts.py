"""Case 18 (S19) - draws two charts in figures/ from results_S19:
  chart_S19_fe_vs_dnv.png     dent from LS-DYNA against the DNV-RP-C204 Eq. 3.6 dent, all 14 runs
  chart_S19_force_dent.png    force against dent for the tube 4 D long, with the DNV curve, BOX and PIPE, D/t 40 and 80
Run from the case folder after post/post_S19.py:   python post/make_S19_charts.py   (numpy, matplotlib)"""
import csv, math, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(CASE, 'results_S19')
FIG = os.path.join(CASE, 'figures')
D = 1000.0
INK, INK2, RED, GREY = '#191919', '#666666', '#ec4647', '#9a9a9a'
COL = {('BOX', 40): '#0b3d91', ('BOX', 80): '#6fa8f0', ('PIPE', 40): '#b45f06', ('PIPE', 80): '#f6b26b'}
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 14, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2})
rows = list(csv.DictReader(open(os.path.join(RES, 'S19_results.csv'))))
for r in rows:
    r['dt'] = int(r['D_t']); r['L'] = int(float(r['L_over_D']))

fig, a = plt.subplots(figsize=(9, 8))
lim = 280
a.fill_between([0, lim], [0, 0.9 * lim], [0, 1.1 * lim], color='#eeeeee', label='within 10 %')
a.plot([0, lim], [0, lim], color=INK2, lw=1)
for r in rows:
    k = (r['object'], r['dt'])
    a.scatter(float(r['DNV_dent_mm']), float(r['dent_obj_max_mm']), s=90 if r['L'] == 4 else 130,
              color=COL[k] if r['L'] == 4 else 'white', edgecolor=COL[k], lw=2.2, zorder=3)
for k, c in COL.items():
    a.scatter([], [], s=90, color=c, label='%s, D/t %d' % (k[0].lower(), k[1]))
a.scatter([], [], s=130, color='white', edgecolor=INK2, lw=2.2, label='pipe, tube 12 D long')
for r in rows:
    if r['L'] == 12:
        a.annotate('12 D', (float(r['DNV_dent_mm']), float(r['dent_obj_max_mm'])), xytext=(8, 4), textcoords='offset points',
                   fontsize=12, color=INK2)
a.set_xlim(0, lim); a.set_ylim(0, lim); a.set_aspect('equal')
a.set_xlabel('dent from DNV-RP-C204 Eq. 3.6 (mm)'); a.set_ylabel('dent from LS-DYNA (mm)')
a.grid(color='#e6e6e6'); a.legend(frameon=False, fontsize=12, loc='upper left')
a.set_title('Case 18 - dropped object on a tube D = 1 m:\nLS-DYNA dent against the DNV dent (same energy)', loc='left', color=INK)
fig.tight_layout(); os.makedirs(FIG, exist_ok=True)
fig.savefig(os.path.join(FIG, 'chart_S19_fe_vs_dnv.png'), dpi=150); plt.close(fig)

fig, ax = plt.subplots(1, 2, figsize=(15, 6.2), sharey=False)
w = np.linspace(0, 0.26, 200)
for a, dt in zip(ax, (40, 80)):
    for obj, bd in (('BOX', 1.0), ('PIPE', 0.0)):
        rr = [r for r in rows if r['dt'] == dt and r['object'] == obj and r['L'] == 4]
        r = max(rr, key=lambda q: float(q['energy_MJ']))
        h = np.genfromtxt(os.path.join(RES, r['job'] + '_history.csv'), delimiter=',', names=True)
        i = int(np.argmax(h['dent_obj_mm'])) + 1
        a.plot(np.maximum(h['dent_obj_mm'][:i], 0) / D, h['force_MN'][:i], color=COL[(obj, dt)], lw=2.2,
               label='LS-DYNA, %s (%s MJ)' % (obj.lower(), r['energy_MJ']))
        t, fy = float(r['t_mm']), float(r['fy_MPa'])
        F = fy * t * t / 4 * math.sqrt(D / t) * (22 + 1.2 * bd) * w ** (1.925 / (3.5 + bd)) / 1e6
        a.plot(w, F, color=COL[(obj, dt)], lw=1.6, ls='--', label='DNV, B/D = %g' % bd)
    a.set_xlim(0, 0.26); a.set_ylim(0)
    a.set_xlabel('dent / D'); a.set_ylabel('force (MN)'); a.grid(color='#e6e6e6'); a.legend(frameon=False, fontsize=12)
    a.set_title('D/t %d (t = %g mm)' % (dt, D / dt), loc='left', color=INK)
fig.suptitle('Case 18 - force against dent: LS-DYNA (largest energy) and the DNV curve', x=0.01, ha='left', color=INK)
fig.tight_layout(); fig.savefig(os.path.join(FIG, 'chart_S19_force_dent.png'), dpi=150)
print('saved')
