"""Case 20 (S22) - draws two charts in figures/ from results_panel:
  chart_S22_curves.png     average stress against end shortening, plate bow towards the plate (BP) and towards the
                           stiffeners (BS), for the 4 panels, with the DNV-CG-0128 ultimate stress
  chart_S22_fe_vs_dnv.png  FE ultimate stress (BP, BS) against the DNV-CG-0128 ultimate stress
Run from the case folder:   python post/make_S22_charts.py   (numpy, matplotlib)"""
import csv, glob, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(CASE, 'results_panel')
FIG = os.path.join(CASE, 'figures')
FY, E = 355.0, 210000.0
INK, INK2 = '#191919', '#666666'
C_BP, C_BS, C_DNV = '#0b3d91', '#b45f06', '#ec4647'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 14, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2})

fe = {}
for f in glob.glob(os.path.join(RES, 'panel_results_[AB].csv')):
    for r in csv.DictReader(open(f)):
        fe[r['job']] = r
dnv = {r['panel']: r for r in csv.DictReader(open(os.path.join(RES, 'dnv_check.csv')))}
PANELS = [('P1_T250_t15', 'P1: T 250, plate 15 mm, span 3 m'),
          ('P2_T250_t11', 'P2: T 250, plate 11 mm, span 3 m'),
          ('P3_FB200_t15', 'P3: flat bar 200 x 14, plate 15 mm, span 3 m'),
          ('P4_T250_t15_L4500', 'P4: T 250, plate 15 mm, span 4.5 m')]


def curve(job):
    d = np.genfromtxt(os.path.join(RES, job + '_curve.csv'), delimiter=',', names=True)
    return d['end_shortening_mm'], d['average_stress_MPa']


fig, ax = plt.subplots(2, 2, figsize=(14, 10))
for a, (p, title) in zip(ax.flat, PANELS):
    span = float(dnv[p]['span'])
    u_y = FY / E * span                                   # yield shortening of the span
    for d, c, lab in (('BP', C_BP, 'FE, bow towards the plate'), ('BS', C_BS, 'FE, bow towards the stiffeners')):
        u, s = curve('SP_%s_%s' % (p, d))
        a.plot(u / u_y, s, color=c, lw=2.2, label=lab)
    if p == 'P1_T250_t15':
        u, s = curve('SP_P1_T250_t15_BP_MESH2')
        a.plot(u / u_y, s, color=C_BP, lw=1.4, ls=':', label='FE, bow towards the plate, finer mesh')
    sd = float(dnv[p]['DNV_ultimate_MPa'])
    a.axhline(sd, color=C_DNV, lw=1.6, ls='--', label='DNV-CG-0128 ultimate (%s)' % dnv[p]['governing_mode'].split(' ', 1)[1])
    a.set_xlim(0, 3); a.set_ylim(0, 320)
    a.set_xlabel('end shortening / yield shortening'); a.set_ylabel('average stress (MPa)')
    a.grid(color='#e6e6e6'); a.set_title(title, loc='left', color=INK, fontsize=14)
    a.legend(frameon=False, fontsize=11, loc='lower right')
fig.suptitle('Case 20 - stiffened panels in compression: Abaqus (GMNIA) and the DNV-CG-0128 ultimate stress',
             x=0.01, ha='left', color=INK)
fig.tight_layout(); os.makedirs(FIG, exist_ok=True)
fig.savefig(os.path.join(FIG, 'chart_S22_curves.png'), dpi=150); plt.close(fig)

fig, a = plt.subplots(figsize=(11, 6))
x = np.arange(len(PANELS)); w = 0.26
bp = [float(fe['SP_%s_BP' % p]['FE_ultimate_MPa']) for p, _ in PANELS]
bs = [float(fe['SP_%s_BS' % p]['FE_ultimate_MPa']) for p, _ in PANELS]
dv = [float(dnv[p]['DNV_ultimate_MPa']) for p, _ in PANELS]
for off, vals, c, lab in ((-w, bp, C_BP, 'FE, bow towards the plate'), (0, bs, C_BS, 'FE, bow towards the stiffeners'),
                          (w, dv, C_DNV, 'DNV-CG-0128 App. E')):
    b = a.bar(x + off, vals, w * 0.92, color=c, label=lab)
    for xi, v in zip(x + off, vals):
        a.text(xi, v + 3, '%.0f' % v, ha='center', fontsize=11, color=INK2)
for xi, s_, d_ in zip(x, bs, dv):
    a.text(xi, 296, '%+.1f %%' % (100 * (min(s_, bp[list(x).index(xi)]) / d_ - 1)), ha='center', fontsize=12, color=INK)
a.set_xticks(x); a.set_xticklabels([p.split('_')[0] for p, _ in PANELS])
a.set_ylim(0, 360); a.set_ylabel('ultimate average stress (MPa)')
a.grid(axis='y', color='#e6e6e6'); a.legend(frameon=False, fontsize=12, loc='upper left', ncol=3)
a.set_title('Case 20 - ultimate stress of 4 stiffened panels (S355): Abaqus against DNV\n'
            '(numbers at the top: weaker FE case against DNV)', loc='left', color=INK)
fig.tight_layout(); fig.savefig(os.path.join(FIG, 'chart_S22_fe_vs_dnv.png'), dpi=150)
print('saved')
