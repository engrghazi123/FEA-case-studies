"""Case 21 (S25 + S26 + L20, loaded end kept plane) - draws two charts in figures/:
  chart_S23_dimple_size.png   T 300 rings, 1 m apart: collapse pressure against the size of the starting dimple, with the
                              DNVGL-RP-C202 value, the buckling load of the perfect shell and the oval-only runs
  chart_S23_fe_vs_dnv.png     all four ring designs: Abaqus (20 mm dimple) against DNVGL-RP-C202
Run from the case folder:   python post/make_S23_charts.py   (numpy, matplotlib)"""
import csv, glob, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(CASE, 'figures')
INK, INK2, BLUE, RED, GREY = '#191919', '#666666', '#0b3d91', '#ec4647', '#9a9a9a'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 14, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2})

fe = {}
for f in glob.glob(os.path.join(CASE, 'results_ring_S25', 'ring_results_*.csv')) + \
        glob.glob(os.path.join(CASE, 'results_ring_S26', 'ring_results_*.csv')) + \
        glob.glob(os.path.join(CASE, 'results_ring_L20', 'ring_results_*.csv')):
    for r in csv.DictReader(open(f)):
        fe[r['job']] = float(r['GMNIA_collapse_MPa'])
dnv = {r['ring']: r for r in csv.DictReader(open(os.path.join(CASE, 'results_ring', 'dnv_check.csv')))}
LBA = {'FLAT_180x20': 1.8526, 'TEE_300': 1.8954, 'TEE_300_L750': 2.9555, 'TEE_450': 1.9445}   # S25 / L20 run logs (MPa), loaded end plane

# --- chart 1: dimple size
fig, a = plt.subplots(figsize=(11, 6.5))
amp = np.array([5.0, 10.0, 20.0])
p = np.array([fe['RC_TEE_300_A5'], fe['RC_TEE_300_A10'], fe['RC_TEE_300']])
a.plot(amp, p, color=BLUE, marker='o', ms=10, lw=2.4, label='Abaqus collapse, dimple in the bay next to an end (worst place)')
for x, y in zip(amp, p):
    a.annotate('%.3f MPa' % y, (x, y), xytext=(8, 8), textcoords='offset points', fontsize=12, color=BLUE)
pd = float(dnv['TEE_300']['p_DNV_MPa'])
a.axhline(pd, color=RED, ls='--', lw=1.8, label='DNVGL-RP-C202: %.3f MPa (shell between rings)' % pd)
a.axhline(LBA['TEE_300'], color=GREY, ls=':', lw=1.8, label='buckling load of the perfect shell: %.2f MPa' % LBA['TEE_300'])
a.scatter([20.0], [fe['RC_TEE_300_MID20']], marker='s', s=110, color='white', edgecolor=BLUE, lw=2, zorder=3,
          label='20 mm dimple moved to a middle bay: %.3f MPa' % fe['RC_TEE_300_MID20'])
a.scatter([0.0], [fe['RC_TEE_300_OVAL20']], marker='^', s=130, color='white', edgecolor=BLUE, lw=2, zorder=3,
          label='no dimple, only the whole cylinder 20 mm oval:\nsudden buckle at %.2f MPa (no clear peak, upper limit)' % fe['RC_TEE_300_OVAL20'])
a.set_xlim(-1, 22); a.set_ylim(0, 2.0)
a.set_xlabel('size of the starting dimple between the rings (mm)')
a.set_ylabel('outside water pressure at collapse (MPa)')
a.grid(color='#e6e6e6'); a.legend(frameon=True, framealpha=0.95, edgecolor='none', fontsize=12, loc='lower left')
a.annotate('%.3f MPa' % fe['RC_TEE_300_MID20'], (20.0, fe['RC_TEE_300_MID20']), xytext=(-95, 6), textcoords='offset points', fontsize=12, color=BLUE)
a.set_title('Case 21 - collapse pressure against the size of the starting dimple\n'
            '(r 4 m, t 20 mm, T 300 rings 1 m apart, bulkhead ends)', loc='left', color=INK)
fig.tight_layout(); os.makedirs(FIG, exist_ok=True)
fig.savefig(os.path.join(FIG, 'chart_S23_dimple_size.png'), dpi=150); plt.close(fig)

# --- chart 2: four ring designs
RINGS = [('FLAT_180x20', 'flat bar 180x20\n1 m apart'), ('TEE_300', 'T 300\n1 m apart'),
         ('TEE_450', 'T 450\n1 m apart'), ('TEE_300_L750', 'T 300\n0.75 m apart')]
fig, a = plt.subplots(figsize=(13, 6.5))
x = np.arange(len(RINGS)); w = 0.36
v_fe = [fe['RC_' + k] for k, _ in RINGS]
v_dn = [float(dnv[k]['p_DNV_MPa']) for k, _ in RINGS]
a.bar(x - w / 2, v_fe, w * 0.92, color=BLUE, label='Abaqus collapse, 20 mm dimple')
a.bar(x + w / 2, v_dn, w * 0.92, color=RED, label='DNVGL-RP-C202')
for xi, v in zip(x - w / 2, v_fe):
    a.text(xi, v + 0.03, '%.2f' % v, ha='center', fontsize=12, color=INK2)
for xi, (k, _), v in zip(x + w / 2, RINGS, v_dn):
    a.text(xi, v + 0.03, '%.2f\n(%s)' % (v, 'ring' if dnv[k]['governs'] == 'panel ring' else 'shell'),
           ha='center', fontsize=11, color=INK2)
a.scatter([x[0] - w / 2, x[1] - w / 2], [fe['RC_FLAT_180x20_OVAL20'], fe['RC_TEE_300_OVAL20']], marker='^', s=130, color='white', edgecolor=BLUE, lw=2,
          zorder=3, label='Abaqus, whole cylinder 20 mm oval (flat bar: peak; T 300: no clear peak)')
a.set_xticks(x); a.set_xticklabels([l for _, l in RINGS])
a.set_ylim(0, 2.5); a.set_ylabel('outside water pressure at collapse (MPa)')
a.grid(axis='y', color='#e6e6e6'); a.legend(frameon=False, fontsize=12, loc='upper right')
a.set_title('Case 21 - four ring designs: Abaqus (bulkhead ends) against DNVGL-RP-C202', loc='left', color=INK)
fig.tight_layout(); fig.savefig(os.path.join(FIG, 'chart_S23_fe_vs_dnv.png'), dpi=150)
print('saved')
