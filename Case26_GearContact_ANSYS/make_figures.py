# -*- coding: utf-8 -*-
"""Charts from results_summary.csv:              python make_figures.py
The stress picture and the video also need the large ANSYS tables (not stored here): see make_pictures.py"""
import csv, os
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import gear_mesh as G, hand_formulas as H
INK, INK2, GRID, OR, BL = '#191919', '#666666', '#e6e6e6', '#d9620a', '#257de0'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 13, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})
R = [{k: (v if k == 'job' else float(v)) for k, v in r.items()} for r in csv.DictReader(open('results_ansys/results_summary.csv' if os.path.exists('results_ansys') else 'results_summary.csv'))]
sel = lambda j: sorted([r for r in R if r['job'] == j], key=lambda r: (r['position_mm'], r['torque_Nm']))
col = lambda rows, k: np.array([r[k] for r in rows])
A, B, C, D = [sel(j) for j in ('GC_A_norelief', 'GC_B_relief', 'GC_C_fine', 'GC_D_stages')]
T8 = 239.3; PUB = {35.3: 570, 60.8: 750, 94.1: 930, 135.3: 1120, 183.4: 1300, 239.3: 1490}       # published Hertz pressure at the pitch point, MPa (two decimals in GPa)
g1, g2 = H.u['gE'] - G.PB, H.u['gA'] + G.PB                       # single tooth contact between these positions


def frame(t1, t2, sub, h=10.8, left=.12):
    fig, ax = plt.subplots(figsize=(10.8, h), dpi=100); fig.subplots_adjust(left=left, right=.95, top=.76, bottom=.13)
    fig.text(.04, .945, t1, fontsize=24, fontweight='bold', color=INK); fig.text(.04, .9, t2, fontsize=24, fontweight='bold', color=OR)
    fig.text(.04, .815, sub, fontsize=13.5, color=INK2); ax.grid(color=GRID); ax.set_axisbelow(True); return fig, ax


def zones(ax, y):
    ax.axvspan(g1, g2, color='#f3f3f3', zorder=0); ax.text((g1 + g2) / 2, y, 'one tooth pair\ncarries all', ha='center', va='top', color=INK2, fontsize=12)
    for x in ((H.u['gA'] + g1) / 2, (g2 + H.u['gE']) / 2): ax.text(x, y, 'two pairs\nshare', ha='center', va='top', color=INK2, fontsize=12)


def save(fig, n): os.makedirs('figures', exist_ok=True); fig.savefig('figures/' + n); plt.close(fig)


XL = 'Contact position along the line of action (mm), 0 = pitch point'
if __name__ == '__main__':
    x = col(A, 'position_mm'); xx = np.linspace(H.u['gA'], H.u['gE'], 200)
    # 1 contact pressure
    pa, pb = col(A, 'pmax_pair_0_MPa'), col(B, 'pmax_pair_0_MPa')
    fig, ax = frame('Two sharp tip corners more than double', 'the contact pressure.' if pa.max() > 2 * H.hertz(T8, 0)[0] else 'CHECK TITLE', 'Highest contact pressure on one tooth pair from first to last contact, ANSYS.\nFZG type C test gears, 239 Nm on the pinion, no friction.\nA finer mesh gives an even higher value at the sharp corners.')
    ax.plot(x, pa, 'o-', color=OR, lw=2.4, label='No tip relief'); ax.plot(x, pb, 'o-', color=BL, lw=2.4, label='Tip relief 40 µm')
    xs = np.linspace(g1, g2, 50); ax.plot(xs, [H.hertz(T8, v)[0] for v in xs], '--', color=INK, lw=2, label='Hertz formula (one pair)')
    top = pa.max() * 1.25; zones(ax, top * .985); ax.set_ylim(0, top); ax.legend(frameon=False, loc='lower center', bbox_to_anchor=(.5, .02)); ax.set_xlabel(XL); ax.set_ylabel('Highest contact pressure (MPa)'); save(fig, '1_contact_pressure.png')
    # 2 root stress
    fig, ax = frame('Root stress is highest where', 'one tooth pair carries the whole load.', 'Highest tension in the tooth root (first principal stress) of one tooth, 239 Nm.\nANSYS, no tip relief. Diamonds: hand formula of the ISO 6336-3 type.')
    for k, c, n in (('root_pinion_tooth0_MPa', OR, 'Pinion (16 teeth)'), ('root_wheel_tooth0_MPa', BL, 'Wheel (24 teeth)')): ax.plot(x, col(A, k), 'o-', color=c, lw=2.4, label=n)
    for k, c in ((0, OR), (1, BL)): r = H.root(k, T8); ax.plot(r['g'], r['stress'], 'D', ms=12, color=c, mec=INK, label='Hand formula, ' + ('pinion' if k == 0 else 'wheel'))
    zones(ax, 445); ax.set_ylim(0, 450); ax.legend(frameon=False, loc='lower center', bbox_to_anchor=(.5, .02)); ax.set_xlabel(XL); ax.set_ylabel('Highest root stress (MPa)'); save(fig, '2_root_stress.png')
    # 3 load share and transmission error
    fig, axs = plt.subplots(2, 1, figsize=(10.8, 10.8), dpi=100, sharex=True); fig.subplots_adjust(left=.12, right=.95, top=.79, bottom=.08, hspace=.22)
    fig.text(.04, .945, 'Tip relief hands the load over softly', fontsize=24, fontweight='bold', color=INK); fig.text(.04, .9, 'and makes the gears turn more evenly.', fontsize=24, fontweight='bold', color=OR)
    fig.text(.04, .845, 'ANSYS, 239 Nm, 33 positions. A constant lag would mean perfectly even turning.', fontsize=13.5, color=INK2)
    for r, c, n in ((A, OR, 'No tip relief'), (B, BL, 'Tip relief 40 µm')):
        axs[0].plot(x, 100 * col(r, 'share_pair_0'), 'o-', color=c, lw=2.4, label=n); y = col(r, 'pinion_turn_um'); axs[1].plot(x, y, 'o-', color=c, lw=2.4, label='%s: varies by %.0f µm' % (n, np.ptp(y)))
    axs[0].set_ylabel('Load on this tooth pair (%)'); axs[0].set_ylim(0, 108); axs[1].set_ylabel('Lag of the wheel (µm)\non the line of action'); axs[1].set_ylim(0, 60); axs[1].set_xlabel(XL)
    for a in axs: a.grid(color=GRID); a.set_axisbelow(True); a.axvspan(g1, g2, color='#f3f3f3', zorder=0)
    axs[0].legend(frameon=False, loc='lower center'); axs[1].legend(frameon=False, loc='lower center'); save(fig, '3_load_share.png')
    # 4 load stages
    fig, ax = frame('Contact pressure at the pitch point:', 'ANSYS follows the Hertz formula.', 'FZG type C gears, six test load stages, one tooth pair in contact.\nPublished: Hertz pressure given in a study of the same gear type.')
    t = np.linspace(1, 260, 200); ax.plot(t, [H.hertz(v, 0)[0] for v in t], '--', color=INK, lw=2, label='Hertz formula'); ax.plot(list(PUB), list(PUB.values()), 's', color=BL, ms=13, mfc='none', mew=2.2, label='Published values')
    ax.plot(col(D, 'torque_Nm'), col(D, 'pmax_pair_0_MPa'), 'o', color=OR, ms=9, label='ANSYS')
    ax.set_xlim(0, 260); ax.set_ylim(0, 1700); ax.legend(frameon=False, loc='lower right'); ax.set_xlabel('Torque on the pinion (Nm)'); ax.set_ylabel('Highest contact pressure (MPa)'); save(fig, '4_load_stages.png')
