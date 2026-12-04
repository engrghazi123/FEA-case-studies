# -*- coding: utf-8 -*-
"""Case 15 charts: pressure-bulge curves and FE burst pressure vs DNV-RP-F101.
Reads results_burst/burst_results.csv and results_burst/<job>_curve.csv; writes figures/*.png.
Run:  python make_L15_charts.py   (normal Python with pandas + matplotlib, no Abaqus)"""
import os
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

RES = os.environ.get('BP_WORK', 'results_burst')
FIG = 'figures'
os.makedirs(FIG, exist_ok=True)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.grid': True, 'grid.color': '#dddddd',
                     'grid.linewidth': 0.6})
COL = ['#2a6fdb', '#e8833a', '#2e9e6a', '#c23b6b', '#7d5bbe', '#8a8a8a', '#b8860b']

r = pd.read_csv(os.path.join(RES, 'burst_results.csv'))
r['base'] = r['job'].str.replace('_X$', '', regex=True)
main = r[~r['job'].str.contains('FINE')].copy()


def curve(job):
    return pd.read_csv(os.path.join(RES, job + '_curve.csv'))


# ---- chart 1: pressure vs outward movement of the inner wall under the patch centre
fig, ax = plt.subplots(figsize=(7.0, 4.4))
order = ['BP_INTACT', 'BP_D25_L200', 'BP_D50_L100', 'BP_D50_L200', 'BP_D50_L400', 'BP_D50_L800', 'BP_D75_L200']
names = {'BP_INTACT': 'no corrosion', 'BP_D25_L200': 'd/t 0.25, L 200 mm', 'BP_D50_L100': 'd/t 0.50, L 100 mm',
         'BP_D50_L200': 'd/t 0.50, L 200 mm', 'BP_D50_L400': 'd/t 0.50, L 400 mm', 'BP_D50_L800': 'd/t 0.50, L 800 mm',
         'BP_D75_L200': 'd/t 0.75, L 200 mm'}
for c, b in zip(COL, order):
    job = main.loc[main['base'] == b, 'job'].iloc[0]
    cv = curve(job)
    ax.plot(cv['U1_inner_under_patch_mm'], cv['pressure_MPa'], color=c, lw=2, label=names[b])
ax.set_xlim(0, 15)
ax.set_ylim(0, 32)
ax.set_xlabel('Outward movement of the inner wall at the patch centre (mm)')
ax.set_ylabel('Internal pressure (MPa)')
ax.set_title('X65 pipe D 508 x t 12.7 mm: pressure up to burst (Abaqus, Riks)', fontsize=11)
ax.legend(frameon=False, fontsize=8.5, loc='lower right')
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'chart_bp_curves.png'), dpi=200)
plt.close(fig)

# ---- chart 2: burst pressure vs patch length (d/t 0.5) and vs depth (L 200)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.0, 4.0))
intact = main.loc[main['base'] == 'BP_INTACT'].iloc[0]
s = main[main['d_over_t'] == 0.5].sort_values('L_mm')
for a in (a1, a2):
    a.axhline(intact['P_FE_MPa'], color='#2a6fdb', ls=':', lw=1.2)
    a.axhline(intact['P_DNV_MPa'], color='#e8833a', ls=':', lw=1.2)
a1.plot(s['L_mm'], s['P_FE_MPa'], 'o-', color='#2a6fdb', lw=2, label='Abaqus')
a1.plot(s['L_mm'], s['P_DNV_MPa'], 's--', color='#e8833a', lw=2, label='DNV-RP-F101')
a1.text(820, intact['P_FE_MPa'] + 0.3, 'no corrosion', fontsize=8, ha='right', color='#555555')
a1.set_xlabel('Patch length L (mm)')
a1.set_ylabel('Burst pressure (MPa)')
a1.set_title('Depth d/t = 0.50', fontsize=10)
a1.set_ylim(10, 31)
a1.legend(frameon=False, fontsize=8.5)
s2 = pd.concat([main[(main['L_mm'] == 200)], main[main['base'] == 'BP_INTACT']]).sort_values('d_over_t')
a2.plot(s2['d_over_t'], s2['P_FE_MPa'], 'o-', color='#2a6fdb', lw=2, label='Abaqus')
a2.plot(s2['d_over_t'], s2['P_DNV_MPa'], 's--', color='#e8833a', lw=2, label='DNV-RP-F101')
a2.set_xlabel('Patch depth d/t')
a2.set_title('Length L = 200 mm (d/t = 0: no corrosion)', fontsize=10)
a2.set_ylim(10, 31)
fig.suptitle('Burst pressure with a corrosion patch (width 100 mm): Abaqus vs DNV-RP-F101', fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'chart_bp_vs_dnv.png'), dpi=200)
plt.close(fig)

# ---- chart 3: mesh check
fig, ax = plt.subplots(figsize=(6.0, 4.0))
for job, c, lab in [('BP_D50_L200', '#2a6fdb', 'normal mesh'), ('BP_D50_L200_FINE', '#c23b6b', 'fine mesh')]:
    cv = curve(job)
    ne = r.loc[r['job'] == job, 'elements'].iloc[0]
    ax.plot(cv['U1_inner_under_patch_mm'], cv['pressure_MPa'], color=c, lw=2, label='%s (%d elements)' % (lab, ne))
ax.set_xlim(0, 15)
ax.set_ylim(0, 25)
ax.set_xlabel('Outward movement of the inner wall at the patch centre (mm)')
ax.set_ylabel('Internal pressure (MPa)')
ax.set_title('Mesh check, d/t 0.50, L 200 mm', fontsize=11)
ax.legend(frameon=False, fontsize=9, loc='lower right')
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'chart_bp_mesh.png'), dpi=200)
plt.close(fig)
print('charts written to', FIG)
