"""Charts for Case 04 part 2 (L1 FAD and L2 fatigue crack growth). Python 3 + matplotlib.
Usage: python make_crack_part2_charts.py      (run after crack_fad.py and crack_growth.py)
Writes figures/chart_crack_fad.png and figures/chart_crack_growth.png"""
import csv, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import crack_inputs as ci

OUT = 'figures'
os.makedirs(OUT, exist_ok=True)
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
BLUE, GREY, RED = '#257de0', '#9c9c9c', '#ec4647'
SEQ = ['#9cc3ef', '#4f97e6', '#1a5ea8']          # light -> dark blue for Kmat 50 / 100 / 150
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 15, 'axes.edgecolor': '#b0b0b0',
                     'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.spines.top': False, 'axes.spines.right': False})
P = 20000.0
K = ci.KSolution('.')

# ---------------- Chart 1: failure assessment diagram ----------------
fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.12, right=0.95, top=0.80, bottom=0.17)
lr = [i * ci.LR_MAX / 600 for i in range(600)] + [ci.LR_MAX, ci.LR_MAX]
fl = [ci.f_fad(v) for v in lr[:-2]] + [ci.f_fad(ci.LR_MAX - 1e-9), 0.0]
ax.fill_between(lr, 0, fl, color='#eef4fc', zorder=0)
ax.plot(lr, fl, color=INK, lw=3, zorder=3)
ax.text(0.50, 0.05, 'SAFE', fontsize=22, color=BLUE, fontweight='bold', zorder=4)
ax.text(1.58, 1.06, 'UNSAFE', fontsize=22, color=RED, fontweight='bold', ha='right', zorder=4)
ax.annotate('Failure line\n(BS 7910 Option 1)', (0.52, ci.f_fad(0.52)), xytext=(0.18, 1.02),
            fontsize=14, color=INK, arrowprops=dict(arrowstyle='-', color=INK2, lw=1.2))
ax.annotate('Plastic collapse\ncut-off  L$_r$ = %.2f' % ci.LR_MAX, (ci.LR_MAX, 0.06), xytext=(1.23, 0.06),
            fontsize=13, color=INK, ha='left', va='center', arrowprops=dict(arrowstyle='-', color=INK2, lw=1.2))
crit = {}
for r in csv.DictReader(open('results_fad_growth/fad_critical.csv')):
    if r['limit_load'] == ci.C_MAIN and r['K_source'] == 'FE':
        crit[float(r['Kmat_MPa_sqrt_m'])] = float(r['a_crit_mm'])
labels_xy = {50.0: (0.77, 0.86), 100.0: (1.045, 0.565), 150.0: (1.105, 0.395)}
for km, col in zip(ci.KMAT_MPA_SQRT_M, SEQ):
    kmat = ci.kmat_nmm(km)
    pts = []
    a = 0.1 * ci.W
    while a <= crit[km] + 1e-9:
        pts.append((P / ci.limit_load(a), K(a, P) / kmat)); a += 0.05
    ac = crit[km]
    pts.append((P / ci.limit_load(ac), K(ac, P) / kmat))
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=col, lw=3, zorder=5)
    ax.plot(pts[0][0], pts[0][1], 'o', color=col, ms=11, mec='white', mew=2, zorder=6)
    ax.plot(pts[-1][0], pts[-1][1], 'X', color=RED, ms=15, mec='white', mew=1.5, zorder=7)
    x, y = labels_xy[km]
    ax.text(x, y, '%g MPa\u221am \u2192 a = %.1f mm' % (km, ac), fontsize=14, color=INK, fontweight='bold', zorder=8)
ax.annotate('crack starts\na = 5 mm', (P / ci.limit_load(5.0), K(5.0, P) / ci.kmat_nmm(50)), xytext=(0.02, 0.36),
            fontsize=13, color=INK2, arrowprops=dict(arrowstyle='-', color=INK2, lw=1.0))
ax.text(0.77, 0.95, 'Toughness K$_{mat}$ \u2192 critical crack:', fontsize=14, color=INK2)
ax.set_xlim(0, 1.62); ax.set_ylim(0, 1.15)
ax.set_xlabel('L$_r$ = load / plastic collapse load', fontsize=16)
ax.set_ylabel('K$_r$ = K$_I$ / toughness K$_{mat}$', fontsize=16)
ax.grid(color=GRID, lw=1); ax.set_axisbelow(True)
fig.text(0.04, 0.955, 'When does the crack become unsafe?', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, 'For tough steel, collapse decides, not toughness.', fontsize=25, fontweight='bold', color=BLUE)
fig.text(0.04, 0.845, 'Crack in a 3-point bend bar (W = 50, B = 25 mm), S355, load 20 kN. K$_I$ from Abaqus.\n'
         'Each line follows one crack as it grows from a = 5 mm until it reaches the failure line (\u2716).',
         fontsize=14, color=INK2)
fig.text(0.04, 0.035, 'Toughness 100 or 150 MPa\u221am: almost the same critical crack (30.0 vs 30.6 mm), because the\n'
         'ligament is close to plastic collapse. Material: EN 10025-2 minimum values (yield 345, tensile 470 MPa).\n'
         'Collapse load: plane-strain net-section value (lower estimate). Toughness values are a sensitivity sweep.',
         fontsize=12.5, color=INK2)
fig.savefig(os.path.join(OUT, 'chart_crack_fad.png'))
plt.close(fig)

# ---------------- Chart 2: crack length vs cycles ----------------
rows = list(csv.DictReader(open('results_fad_growth/growth_curve.csv')))
lives = {(float(r['Kmat_MPa_sqrt_m']), r['K_source']): (float(r['a_crit_mm']), float(r['life_cycles']))
         for r in csv.DictReader(open('results_fad_growth/growth_lives.csv'))}
fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.12, right=0.95, top=0.80, bottom=0.17)
ac_fe, n_fe = lives[(100.0, 'FE')]
ac_as, n_as = lives[(100.0, 'ASTM')]
nf = [float(r['N_FE']) / 1e6 for r in rows if float(r['a_mm']) <= ac_fe + 1e-6]
af = [float(r['a_mm']) for r in rows if float(r['a_mm']) <= ac_fe + 1e-6]
na = [float(r['N_ASTM']) / 1e6 for r in rows if float(r['a_mm']) <= ac_as + 1e-6]
aa = [float(r['a_mm']) for r in rows if float(r['a_mm']) <= ac_as + 1e-6]
ax.plot(na, aa, color=GREY, lw=3, zorder=3)
ax.plot(nf, af, color=BLUE, lw=3, zorder=4)
ax.plot(n_fe / 1e6, ac_fe, 'X', color=RED, ms=15, mec='white', mew=1.5, zorder=6)
ax.plot(n_as / 1e6, ac_as, 'X', color=RED, ms=15, mec='white', mew=1.5, zorder=6)
ax.axhline(10.0, color=INK2, lw=1, ls=(0, (4, 4)), zorder=1)
n10 = [float(r['N_FE']) for r in rows if abs(float(r['a_mm']) - 10.0) < 0.006][0] / 1e6
ax.annotate('', xy=(0, 11.2), xytext=(n10, 11.2), arrowprops=dict(arrowstyle='<->', color=INK, lw=1.5))
ax.text(n10 / 2, 12.0, '%.0f %% of the life:\nfrom 5 to 10 mm' % (100 * n10 / (n_fe / 1e6)), ha='center',
        fontsize=14, color=INK, fontweight='bold')
ax.text(n_fe / 1e6 - 0.05, ac_fe + 1.0, 'With Abaqus K:\n%.2f million cycles' % (n_fe / 1e6), ha='right',
        fontsize=14, color=BLUE, fontweight='bold')
ax.text(n_as / 1e6 - 0.15, ac_as - 7.0, 'With handbook K\n(ASTM E399):\n%.2f million (%+.1f %%)'
        % (n_as / 1e6, 100 * (n_as - n_fe) / n_fe), ha='right', fontsize=14, color=INK2, fontweight='bold')
ax.set_xlim(0, 3.0); ax.set_ylim(0, 35)
ax.set_xlabel('Load cycles (millions)', fontsize=16)
ax.set_ylabel('Crack length a (mm)', fontsize=16)
ax.grid(color=GRID, lw=1); ax.set_axisbelow(True)
fig.text(0.04, 0.955, 'How long until the crack is critical?', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, 'Most of the life is spent while the crack is small.', fontsize=25, fontweight='bold', color=BLUE)
fig.text(0.04, 0.845, 'Same bar, load cycle 10 \u2192 20 kN (R = 0.5), S355 in air, toughness 100 MPa\u221am.\n'
         'Crack growth law: BS 7910 two-stage mean curve. \u2716 = crack reaches the failure line.',
         fontsize=14, color=INK2)
fig.text(0.04, 0.035, 'The handbook K is up to 2.7 %% higher than the Abaqus K for short cracks. Because the life is spent mostly at\n'
         'short cracks, this makes the predicted life %.1f %% shorter (on the safe side for fatigue).\n'
         'The toughness hardly changes the life (50 \u2192 150 MPa\u221am: %.2f \u2192 %.2f million cycles).'
         % (100 * (n_fe - n_as) / n_fe, lives[(50.0, 'FE')][1] / 1e6, lives[(150.0, 'FE')][1] / 1e6),
         fontsize=12.5, color=INK2)
fig.savefig(os.path.join(OUT, 'chart_crack_growth.png'))
plt.close(fig)
print('charts written')
