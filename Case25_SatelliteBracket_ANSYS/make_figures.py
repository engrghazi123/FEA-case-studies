# -*- coding: utf-8 -*-
"""Charts from the result tables:              python make_figures.py
The stress and mode pictures and the video also need the ANSYS .rst files (not stored here): see make_pictures.py"""
import csv, glob, os, re
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
INK, INK2, GRID, OR, BL = '#191919', '#666666', '#e6e6e6', '#d9620a', '#257de0'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 13, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2,
                     'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})
Q, PF, PG = 10., [20., 50., 800., 2000.], [.026, .16, .16, .026]
psd = lambda f: np.exp(np.interp(np.log(f), np.log(PF), np.log(PG)))


def result(job):
    L = open('results_ansys/%s_RESULT.txt' % job).read().splitlines()
    num = lambda s: [float(x) for x in s.split()]
    M = [num(l) for l in L[6:]]
    return dict(grms=num(L[2]), sig=num(L[4])[0], node=int(num(L[4])[1]), xyz=num(L[4])[2:], f=[m[1] for m in M], em=[m[2:5] for m in M])


def miles(r, i):                                            # main mode = largest effective mass in the shaking direction
    k = int(np.argmax([e[i] for e in r['em']])); f = r['f'][k]
    return k + 1, f, float(np.sqrt(np.pi / 2 * f * Q * psd(f)))


def frame(t1, t2, sub, h=10.8):
    fig, ax = plt.subplots(figsize=(10.8, h), dpi=100); fig.subplots_adjust(left=.12, right=.95, top=.76, bottom=.13)
    fig.text(.04, .945, t1, fontsize=24, fontweight='bold', color=INK); fig.text(.04, .9, t2, fontsize=24, fontweight='bold', color=OR)
    fig.text(.04, .815, sub, fontsize=13.5, color=INK2); ax.grid(color=GRID); ax.set_axisbelow(True)
    return fig, ax


CCX = {(r['model'], r['direction']): r for r in csv.DictReader(open('calculix_check/expected.csv'))} if os.path.exists('calculix_check/expected.csv') else {}

if __name__ == '__main__':
    # table of all results
    rows = []
    for m in ('SB_A_start', 'SB_B_light', 'SB_C_light_fine'):
        for i, d in enumerate('XYZ'):
            r = result(m + '_' + d); k, f, g = miles(r, i)
            rows.append(dict(model=m, direction=d, f1_Hz=round(r['f'][0], 1), main_mode=k, main_mode_Hz=round(f, 1), unit_grms=round(r['grms'][i], 3),
                             miles_grms=round(g, 1), miles_over_full_pct=round(100 * (g / r['grms'][i] - 1)), sig3_MPa=round(r['sig'], 1),
                             x=r['xyz'][0], y=r['xyz'][1], z=r['xyz'][2]))
    with open('results_summary.csv', 'w', newline='') as fh:
        w = csv.DictWriter(fh, rows[0]); w.writeheader(); w.writerows(rows)
    R = {(r['model'], r['direction']): r for r in rows}

    # 2: search
    D = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open('calculix_check/design_search.csv'))]
    fig, ax = frame('Same test, same limit: the bracket', 'goes from 757 g to 240 g.',
                    '72 designs solved in CalculiX, then the start and the light design solved in ANSYS.\nHighest 3-sigma stress of the three shaking directions, NASA qualification level (14.1 g rms).')
    s = [max(r['sig3_X_MPa'], r['sig3_Y_MPa'], r['sig3_Z_MPa']) for r in D]
    ok = [a <= 234 and r['f1_Hz'] >= 150 and min(r['tb_mm'], r['ts_mm'], r['tr_mm']) >= 2 for a, r in zip(s, D)]
    for v, c, lab in ((True, BL, 'CalculiX search: inside all limits'), (False, '#b5b5b5', 'CalculiX search: outside a limit')):
        ax.scatter([1000 * r['mass_kg'] for r, o in zip(D, ok) if o == v], [a for a, o in zip(s, ok) if o == v], s=55, color=c, alpha=.75, label=lab, lw=0)
    pts = {}
    for m, n in (('SB_A_start', 'start design'), ('SB_B_light', 'light design')):
        a = max(R[m, d]['sig3_MPa'] for d in 'XYZ'); w = {'SB_A_start': 757, 'SB_B_light': 240}[m]; pts[m] = (w, a)
        ax.scatter([w], [a], s=230, color=OR, marker='D', zorder=5, label='ANSYS: start and light design' if m == 'SB_A_start' else None)
    ax.annotate('start design\n757 g, %.0f MPa' % pts['SB_A_start'][1], pts['SB_A_start'], xytext=(-10, 28), textcoords='offset points', ha='center', fontsize=14, fontweight='bold')
    ax.annotate('light design\n240 g, %.0f MPa' % pts['SB_B_light'][1], pts['SB_B_light'], xytext=(235, 62), ha='center', fontsize=14, fontweight='bold', arrowprops=dict(arrowstyle='-', color=INK2))
    ax.axhline(234, color=INK, lw=1.8, ls='--'); ax.text(805, 238, 'limit 234 MPa', ha='right', fontsize=13)
    ax.set_xlim(150, 810); ax.set_ylim(0, 480); ax.set_xlabel('Bracket mass (g)', fontsize=14); ax.set_ylabel('Highest 3-sigma von Mises stress (MPa)', fontsize=14)
    ax.legend(loc='upper right', frameon=False)
    fig.text(.04, .03, 'Other limits: first natural frequency at least 150 Hz, walls at least 2 mm. A few points may lie above the chart.' if max(s) > 480 else
             'Other limits: first natural frequency at least 150 Hz, walls at least 2 mm.', fontsize=12, color=INK2)
    fig.savefig('figures/2_design_search.png'); plt.close(fig)

    # 3: spectrum
    fig, ax = frame('The light bracket is softer,', 'so the unit is shaken less sideways.',
                    'Acceleration spectrum of the 5 kg unit, shaken along X (sideways), ANSYS.\nNASA GSFC-STD-7000B qualification input, damping 5 %.')
    f = np.geomspace(20, 2000, 400); ax.plot(f, psd(f), color='#8c8c8c', lw=2.5, ls='--', label='Input at the panel: 14.1 g rms')
    for m, c, n in (('SB_A_start', BL, 'Start design, 757 g'), ('SB_B_light', OR, 'Light design, 240 g')):
        a = np.array([[float(x) for x in l.split(',')] for l in open('results_ansys/%s_X_spectrum.csv' % m).read().splitlines()[1:]]); a = a[(a[:, 0] > 0) & (a[:, 0] < 2000) & (a[:, 1] > 0)]
        ax.plot(a[:, 0], a[:, 1], color=c, lw=2.8, label='%s: %.1f g rms' % (n, R[m, 'X']['unit_grms']))
    ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xlim(20, 2000); ax.set_ylim(1e-4, 60); ax.set_xticks([20, 50, 100, 200, 500, 1000, 2000]); ax.set_xticklabels(['20', '50', '100', '200', '500', '1000', '2000']); ax.minorticks_off()
    ax.set_xlabel('Frequency (Hz)', fontsize=14); ax.set_ylabel('Acceleration spectrum (g²/Hz)', fontsize=14); ax.legend(loc='upper left', frameon=False)
    fig.savefig('figures/3_unit_spectrum.png'); plt.close(fig)

    # 4: Miles
    fig, ax = frame("Miles' equation overestimates", 'by 15 to 61 % here.' , 'Acceleration of the 5 kg unit (g rms). Miles uses only the main mode of each direction.\nANSYS uses all 24 modes together.')
    lab, y = [], 0
    lo, hi = min(r['miles_over_full_pct'] for r in rows[:6]), max(r['miles_over_full_pct'] for r in rows[:6]); fig.texts[1].set_text('by %d to %d %% here.' % (lo, hi))
    for i, r in enumerate(rows[:6]):
        x = i + (.6 if i > 2 else 0); lab.append((x, ('Start\n' if i < 3 else 'Light\n') + r['direction']))
        for dx, v, c, n in ((-.2, r['unit_grms'], OR, 'ANSYS, all modes'), (.2, r['miles_grms'], '#9c9c9c', "Miles' equation, one mode")):
            ax.bar(x + dx, v, .37, color=c, label=n if i == 0 else None); ax.text(x + dx, v + .6, '%.1f' % v, ha='center', fontsize=12.5, color=INK)
    ax.set_xticks([a for a, _ in lab]); ax.set_xticklabels([b for _, b in lab], fontsize=14); ax.grid(axis='x', visible=False)
    ax.set_ylim(0, 52); ax.set_ylabel('Unit acceleration (g rms)', fontsize=14); ax.legend(loc='upper right', frameon=False)
    fig.text(.04, .03, 'X = sideways, Y = away from the panel, Z = up. Damping 5 %.', fontsize=12, color=INK2)
    fig.savefig('figures/4_miles.png'); plt.close(fig)
    for r in rows: print(r)
