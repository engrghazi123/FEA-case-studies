"""Case 12c (S17) - draws figures/chart_S17_force_crush.png: crushing force against plate travel for US1-US4,
S16 (steel curve flat after the tensile strength) and S17 (curve rising after it), with the mean force of each run
up to 235 mm and the test mean force. Run from the case folder after post/post_S17.py (numpy, matplotlib, lasso-python)."""
import csv, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from lasso.dyna import Binout

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S16 = os.path.join(CASE, '..', 'Case12b_Tube_Crush_Trigger', 'runs')
INK, INK2, RED = '#191919', '#666666', '#ec4647'
C16, C17 = '#9a9a9a', '#257de0'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 13, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2})
SIZE = {'US1': '100 x 2.2', 'US2': '100 x 2.8', 'US3': '100 x 3.0', 'US4': '100 x 4.2'}
rows = {r['tube']: r for r in csv.DictReader(open(os.path.join(CASE, 'results_S17', 'S17_results.csv')))}


def curve(path):
    b = Binout(os.path.join(path, 'binout*'))
    t = np.array(b.read('spcforc', 'time'))
    F = np.abs(np.array(b.read('spcforc', 'z_resultant'))) / 1000.0
    d = np.where(t < 0.01, 1000.0 * t * t / 0.02, 1000.0 * (t - 0.005))
    return d, F


fig, ax = plt.subplots(2, 2, figsize=(15, 10))
for a, s in zip(ax.ravel(), ['US1', 'US2', 'US3', 'US4']):
    r = rows[s]
    d6, F6 = curve(os.path.join(S16, s + '_HD_R2CT'))
    d7, F7 = curve(os.path.join(CASE, 'runs', s + '_HX_R2CT'))
    a.plot(d6, F6, color=C16, lw=1.2, label='S16: flat after tensile strength')
    a.plot(d7, F7, color=C17, lw=1.2, label='S17: rising after tensile strength')
    a.plot([0, 235], [float(r['S16_Pm_235'])] * 2, color=C16, lw=2.5, ls=(0, (6, 2)))
    a.plot([0, 235], [float(r['S17_Pm_235'])] * 2, color=C17, lw=2.5, ls=(0, (2, 1.5)))
    a.axhline(float(r['test_Pm_kN']), color=RED, lw=2, label='test mean force')
    a.text(0.98, 0.97, 'mean force to 235 mm (dashed):\nS16 %s kN, S17 %s kN\ntest %s kN' % (r['S16_Pm_235'], r['S17_Pm_235'], r['test_Pm_kN']),
           transform=a.transAxes, ha='right', va='top', fontsize=11, color=INK,
           bbox=dict(facecolor='white', edgecolor='#cccccc', boxstyle='round,pad=0.4'))
    a.set_xlim(0, 300); a.set_ylim(0, 1.25 * float(r['test_Pu_kN']))
    p16 = float(r['S17_vs_S16_235_pct']) + 0.0
    a.set_title('%s (%s mm): S17 mean %s %% vs S16, %+.1f %% vs test' % (s, SIZE[s], ('%+.1f' % p16).replace('-0.0', '0.0'),
                float(r['S17_vs_test_235_pct'])), loc='left', color=INK, fontsize=13)
    a.set_xlabel('plate travel (mm)'); a.set_ylabel('force (kN)'); a.grid(color='#e6e6e6')
h, l = ax[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc='lower center', ncol=3, frameon=False, fontsize=12)
fig.suptitle('Case 12c - does steel hardening after the tensile strength raise the crushing force?  (hardly: 0-1 %)',
             x=0.01, ha='left', color=INK, fontsize=15)
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(os.path.join(CASE, 'figures', 'chart_S17_force_crush.png'), dpi=150)
print('saved')
