# -*- coding: utf-8 -*-
"""Case 16 charts: hoop stress around the hole (Abaqus vs Lekhnitskii), Kt per laminate, mesh and width check.
Reads results_openhole/openhole_results.csv and results_openhole/<job>_hole.csv; writes figures/*.png.
Run:  python make_L16_charts.py   (normal Python with pandas + matplotlib, no Abaqus)"""
import os
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

RES = os.environ.get('OH_WORK', 'results_openhole')
FIG = 'figures'
os.makedirs(FIG, exist_ok=True)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.grid': True, 'grid.color': '#dddddd',
                     'grid.linewidth': 0.6})
BLUE, ORANGE, RED, GREY = '#2a6fdb', '#e8833a', '#c23b6b', '#8a8a8a'
NAMES = {'ISO': 'steel (check)', 'UD0': '[0]8 - fibres along the load', 'UD90': '[90]8 - fibres across the load',
         'CP': '[0/90]2s - cross-ply', 'QI': '[0/45/-45/90]s - quasi-isotropic', 'AP': '[45/-45]2s - angle-ply'}
ORDER = ['ISO', 'UD0', 'UD90', 'CP', 'QI', 'AP']
r = pd.read_csv(os.path.join(RES, 'openhole_results.csv'))


def hole(job):
    return pd.read_csv(os.path.join(RES, job + '_hole.csv'))


# ---- chart 1: hoop stress along the hole edge, 6 plates
fig, axs = plt.subplots(2, 3, figsize=(12, 6.6), sharex=True)
for ax, lam in zip(axs.flat, ORDER):
    job = 'OH_%s_2D_%s' % (lam, 'f' if lam == 'UD0' else 'n')
    h = hole(job)
    ax.plot(h['theta_deg'], h['sigma_theta_over_sigma_Lekhnitskii'], color=ORANGE, lw=2.2, label='Lekhnitskii')
    ax.plot(h['theta_deg'][::3], h['sigma_theta_over_sigma_FE'][::3], 'o', ms=3.2, color=BLUE, label='Abaqus (2D)')
    sh = 'OH_%s_SH_n' % lam
    if os.path.exists(os.path.join(RES, sh + '_hole.csv')):
        hs = hole(sh)
        ax.plot(hs['theta_deg'][1::6], hs['sigma_theta_over_sigma_FE'][1::6], 'x', ms=5, color=RED,
                label='Abaqus (shell, real plies)')
    ax.axhline(0, color=GREY, lw=0.8)
    ax.set_title(NAMES[lam], fontsize=10)
    ax.set_xlim(0, 90)
    ax.set_xticks([0, 30, 60, 90])
for ax in axs[1]:
    ax.set_xlabel('Angle on the hole edge from the load direction (deg)')
for ax in axs[:, 0]:
    ax.set_ylabel(r'Hoop stress / applied stress')
hs_, ls_ = axs[1, 0].get_legend_handles_labels()          # the [0/90] panel has all three curves
fig.legend(hs_, ls_, loc='lower center', ncol=3, frameon=False, fontsize=9.5)
fig.suptitle('Stress around a hole in a T300/5208 laminate under tension along the 0 deg direction', fontsize=12)
fig.tight_layout(rect=(0, 0.05, 1, 0.96))
fig.savefig(os.path.join(FIG, 'chart_oh_hoop_stress.png'), dpi=200)
plt.close(fig)

# ---- chart 2: Kt per laminate
fig, ax = plt.subplots(figsize=(8.0, 4.2))
x = range(len(ORDER))
kt_l, kt_fe = [], []
for lam in ORDER:
    row = r[(r['laminate'] == lam) & (r['model'] == '2D') & (r['mesh'] == ('f' if lam == 'UD0' else 'n'))
            & (r['W_over_D'] == 20)].iloc[0]
    kt_l.append(row['Kt_Lekhnitskii'])
    kt_fe.append(row['Kt_FE'])
ax.bar([i - 0.2 for i in x], kt_l, width=0.38, color=ORANGE, label='Lekhnitskii (infinite plate)')
ax.bar([i + 0.2 for i in x], kt_fe, width=0.38, color=BLUE, label='Abaqus (plate width = 20 x hole diameter)')
for i, (a, b) in enumerate(zip(kt_l, kt_fe)):
    ax.text(i + 0.2, b + 0.08, '%.2f' % b, ha='center', fontsize=8.5, color='#333333')
    ax.text(i - 0.2, a + 0.08, '%.2f' % a, ha='center', fontsize=8.5, color='#333333')
ax.set_xticks(list(x))
ax.set_xticklabels(['steel', '[0]8', '[90]8', '[0/90]2s', 'quasi-\nisotropic', '[45/-45]2s'])
ax.set_ylabel('Stress concentration factor Kt')
ax.set_ylim(0, 7.6)
ax.grid(axis='x', visible=False)
ax.legend(frameon=False, fontsize=9, loc='upper right')
ax.set_title('Highest hoop stress / applied stress (for [45/-45]2s at about 55 deg, all others at 90 deg)', fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'chart_oh_kt.png'), dpi=200)
plt.close(fig)

# ---- chart 3: mesh and width check
fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.0, 3.8))
for ax, lam in ((a1, 'UD0'), (a2, 'QI')):
    s = r[(r['laminate'] == lam) & (r['model'] == '2D') & (r['W_over_D'] == 20)].copy()
    s = s.set_index('mesh').loc[['c', 'n', 'f']]
    ax.plot(s['elements'], s['Kt_diff_pct'], 'o-', color=BLUE, lw=2, label='plate width 20 D')
    if lam == 'UD0':
        w = r[(r['laminate'] == 'UD0') & (r['W_over_D'] == 40)].iloc[0]
        ax.plot([w['elements']], [w['Kt_diff_pct']], 's', color=RED, ms=7, label='plate width 40 D (normal mesh)')
        ax.legend(frameon=False, fontsize=8.5, loc='lower right')
    ax.axhline(0, color=ORANGE, lw=1.2)
    ax.set_xscale('log')
    ax.set_xticks([552, 2112, 8064])
    ax.set_xticklabels(['552', '2 112', '8 064'])
    ax.set_xlabel('Elements in the quarter model')
    ax.set_title(NAMES[lam], fontsize=10)
a1.set_ylabel('Kt: Abaqus vs Lekhnitskii (%)')
fig.suptitle('Mesh and width check', fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'chart_oh_mesh.png'), dpi=200)
plt.close(fig)
print('charts written to', FIG)
