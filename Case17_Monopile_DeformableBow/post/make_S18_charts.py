"""Case 17 (S18) - draws two charts in figures/ from results_S18:
  chart_S18_dent_energy.png  left: largest dent for each bow, with the DNV and Case 13 (rigid flat plate) dents;
                             right: where the ship energy goes (monopile / bow)
  chart_S18_force_dent.png   contact force against dent for the 5 runs
Run from the case folder after post/post_S18.py:   python post/make_S18_charts.py   (numpy, matplotlib)"""
import csv, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(CASE, 'results_S18')
FIG = os.path.join(CASE, 'figures')
INK, INK2, RED, GREY = '#191919', '#666666', '#ec4647', '#9a9a9a'
COL = {'RIGID': '#191919', 'STRONG': '#257de0', 'SOFT': '#f08c00'}
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 14, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2})
rows = {r['job']: r for r in csv.DictReader(open(os.path.join(RES, 'S18_results.csv')))}
order = ['BOW_RIGID_11MJ', 'BOW_STRONG_11MJ', 'BOW_SOFT_11MJ', 'BOW_STRONG_25MJ', 'BOW_SOFT_25MJ']
lab = lambda j: '%s\n%s MJ' % (j.split('_')[1].lower(), rows[j]['energy_MJ'].rstrip('0').rstrip('.'))

fig, ax = plt.subplots(1, 2, figsize=(15, 6.2), gridspec_kw=dict(width_ratios=[1.2, 1]))
a = ax[0]
x = np.arange(len(order))
a.bar(x, [float(rows[j]['dent_max_mm']) for j in order], width=0.6, color=[COL[j.split('_')[1]] for j in order])
for k, j in enumerate(order):
    a.text(k, float(rows[j]['dent_max_mm']) + 30, '%.0f' % float(rows[j]['dent_max_mm']), ha='center', color=INK, fontsize=13)
for xs, e in (((-0.4, 2.4), '11'), ((2.6, 4.4), '25')):
    r = rows['BOW_STRONG_%sMJ' % e]
    a.plot(xs, [float(r['DNV_dent_mm'])] * 2, color=RED, lw=2, ls='--')
    a.plot(xs, [float(r['case13_rigid_plate_dent_mm'])] * 2, color=GREY, lw=2, ls=':')
a.plot([], [], color=RED, lw=2, ls='--', label='DNV-RP-C204 dent')
a.plot([], [], color=GREY, lw=2, ls=':', label='Case 13: rigid flat plate')
a.set_xticks(x); a.set_xticklabels([lab(j) for j in order]); a.set_ylabel('largest dent (mm)')
a.set_ylim(0, 2600); a.legend(frameon=False, fontsize=12, loc='upper left'); a.grid(axis='y', color='#e6e6e6')
a.set_title('dent in the monopile', loc='left', color=INK)
a = ax[1]
o2 = order[1:]
mp = np.array([float(rows[j]['IE_monopile_MJ']) for j in o2]); bw = np.array([float(rows[j]['IE_bow_MJ']) for j in o2])
y = np.arange(len(o2))
a.barh(y, mp, color='#257de0', height=0.6, label='monopile')
a.barh(y, bw, left=mp, color='#f08c00', height=0.6, label='bow')
for k, j in enumerate(o2):
    a.text(mp[k] + bw[k] + 0.3, k, 'bow %.0f %%' % float(rows[j]['bow_share_pct']), va='center', color=INK, fontsize=12)
a.set_yticks(y); a.set_yticklabels([lab(j).replace('\n', ' ') for j in o2]); a.invert_yaxis()
a.set_xlabel('energy taken (internal energy, MJ)'); a.set_xlim(0, 30); a.legend(frameon=False, fontsize=12, loc='upper right')
a.grid(axis='x', color='#e6e6e6'); a.set_title('where the energy goes', loc='left', color=INK)
fig.suptitle('Case 17 - ship bow against the IEA 15 MW monopile: rigid, strong and soft bow', x=0.01, ha='left', color=INK)
fig.tight_layout(); os.makedirs(FIG, exist_ok=True)
fig.savefig(os.path.join(FIG, 'chart_S18_dent_energy.png'), dpi=150); plt.close(fig)

fig, a = plt.subplots(figsize=(10, 6.2))
for j in order:
    h = np.genfromtxt(os.path.join(RES, j + '_history.csv'), delimiter=',', names=True)
    i = int(np.argmax(h['dent_mm'])) + 1
    a.plot(h['dent_mm'][:i], h['contact_force_MN'][:i], color=COL[j.split('_')[1]], lw=2.2,
           ls='-' if '11MJ' in j else (0, (6, 2)), label=lab(j).replace('\n', ' '))
a.set_xlabel('dent (mm)'); a.set_ylabel('contact force (MN)'); a.grid(color='#e6e6e6'); a.legend(frameon=False, fontsize=12)
a.set_title('Case 17 - contact force against dent (up to the largest dent)', loc='left', color=INK)
fig.tight_layout(); fig.savefig(os.path.join(FIG, 'chart_S18_force_dent.png'), dpi=150)
print('saved')
