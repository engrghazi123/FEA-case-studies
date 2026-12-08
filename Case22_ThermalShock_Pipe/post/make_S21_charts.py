"""Case 22 (S21) - draws two charts in figures/:
  chart_S21_inside_stress.png  hoop stress at the inside surface against time: exact solution and the three Abaqus runs,
                               and the difference from the exact value in %
  chart_S21_through_wall.png   temperature and hoop stress through the wall at 5 times: exact and Abaqus (SHOCK_N120_DT)
Run from the case folder:   python post/make_S21_charts.py   (numpy, matplotlib)"""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(CASE, 'figures')
EXACT = os.path.join(CASE, 'results_shock', 'exact_fields.csv')
FE = os.path.join(CASE, 'results_shock_DT')
INK, INK2 = '#191919', '#666666'
RUNS = [('SHOCK_N60', '60 elements, time step up to 2 s', '#9fc5f8', 'o'),
        ('SHOCK_N120', '120 elements, time step up to 2 s', '#0b3d91', 's'),
        ('SHOCK_N120_DT', '120 elements, time step up to 0.2 s', '#b45f06', 'D')]
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 14, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2})


def load(f):
    return np.genfromtxt(f, delimiter=',', names=True)


def at_inside(d):
    m = np.isclose(d['r_mm'], 150.0)
    return d['time_s'][m], d['S_hoop_MPa'][m]


ex = load(EXACT)
te, se = at_inside(ex)
fig, ax = plt.subplots(1, 2, figsize=(15, 6.2))
a = ax[0]
a.plot(te, se, color=INK, lw=2.2, label='exact (Bessel series + thick cylinder)')
for job, lab, c, mk in RUNS:
    t, s = at_inside(load(os.path.join(FE, job + '_fields.csv')))
    a.plot(t, s, ls='none', marker=mk, ms=7, mfc='white' if job != 'SHOCK_N120_DT' else c, mec=c, mew=1.8, label='Abaqus, ' + lab)
a.axhline(1000, color='#ec4647', lw=1.4, ls='--', label=r'limit at $t \to 0$: $E\alpha\Delta T/(1-\nu)$ = 1000 MPa')
a.set_xscale('log'); a.set_xlim(0.08, 700); a.set_ylim(0, 1080)
a.set_xlabel('time after the shock (s)'); a.set_ylabel('hoop stress at the inside surface (MPa)')
a.grid(color='#e6e6e6', which='both'); a.legend(frameon=False, fontsize=11, loc='lower left')
a.set_title('Stress at the inside surface', loc='left', color=INK)
a = ax[1]
for job, lab, c, mk in RUNS:
    t, s = at_inside(load(os.path.join(FE, job + '_fields.csv')))
    keep = [i for i, ti in enumerate(t) if ti <= 200.0]
    ref = np.interp(t[keep], te, se)
    a.plot(t[keep], 100 * (s[keep] / ref - 1), color=c, marker=mk, ms=7, lw=1.8, label=lab)
a.axhline(0, color=INK2, lw=1)
a.set_xscale('log'); a.set_xlim(0.08, 250)
a.set_xlabel('time after the shock (s)'); a.set_ylabel('Abaqus / exact - 1 (%)')
a.grid(color='#e6e6e6', which='both'); a.legend(frameon=False, fontsize=12, loc='upper left')
a.set_title('Difference from the exact value (up to 200 s)', loc='left', color=INK)
fig.suptitle('Case 22 - thermal shock in a thick pipe (300 °C → 20 °C inside): Abaqus against the exact solution',
             x=0.01, ha='left', color=INK)
fig.tight_layout(); os.makedirs(FIG, exist_ok=True)
fig.savefig(os.path.join(FIG, 'chart_S21_inside_stress.png'), dpi=150); plt.close(fig)

fe = load(os.path.join(FE, 'SHOCK_N120_DT_fields.csv'))
TIMES = [(0.1, '#0b3d91'), (2.0, '#3d85c6'), (20.0, '#6aa84f'), (100.0, '#b45f06'), (400.0, '#999999')]
fig, ax = plt.subplots(1, 2, figsize=(15, 6.2))
for t, c in TIMES:
    me, mf = np.isclose(ex['time_s'], t), np.isclose(fe['time_s'], t)
    for a, key in zip(ax, ('T_C', 'S_hoop_MPa')):
        a.plot(ex['r_mm'][me], ex[key][me], color=c, lw=2.2, label='t = %g s, exact' % t)
        a.plot(fe['r_mm'][mf][::6], fe[key][mf][::6], ls='none', marker='o', ms=5, mfc='white', mec=c, mew=1.5,
               label='t = %g s, Abaqus' % t)
ax[0].set_ylabel('temperature (°C)'); ax[1].set_ylabel('hoop stress (MPa)')
for a, ttl in zip(ax, ('Temperature through the wall', 'Hoop stress through the wall')):
    a.set_xlabel('radius (mm): inside 150, outside 190'); a.set_xlim(150, 190)
    a.grid(color='#e6e6e6'); a.set_title(ttl, loc='left', color=INK)
ax[1].axhline(0, color=INK2, lw=1)
h, l = ax[1].get_legend_handles_labels()
ax[1].legend(h, l, frameon=False, fontsize=10, ncol=2, loc='upper right')
fig.suptitle('Case 22 - through the wall: exact solution (lines) and Abaqus, 120 elements, small time steps (circles)',
             x=0.01, ha='left', color=INK)
fig.tight_layout(); fig.savefig(os.path.join(FIG, 'chart_S21_through_wall.png'), dpi=150)
print('saved')
