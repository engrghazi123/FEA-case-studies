"""Chart for Case 05 (bolted L-flange segment): bolt force vs wall force, Abaqus vs Schmidt-Neuper.
Python 3 + matplotlib. Usage: python make_flange_charts.py  (in Case05_Bolted_Flange, after the server runs)
Writes figures/chart_flange_ltf.png and results_flange/schmidt_neuper.csv"""
import csv, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT = 'figures'
os.makedirs(OUT, exist_ok=True)
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
BLUE, GREY, RED = '#257de0', '#9c9c9c', '#ec4647'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 15, 'axes.edgecolor': '#b0b0b0',
                     'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.spines.top': False, 'axes.spines.right': False})
# Schmidt-Neuper, with the paper's values (Madsen et al. 2017, Table 3 and 6)
A_, B_, FV = 150.0, 120.0, 1680.0       # mm, mm, kN
P, Q = 0.17, 0.83
LAM = (0.7 * A_ + B_) / (0.7 * A_)      # 2.143
Z1 = (A_ - 0.5 * B_) / (A_ + B_) * FV   # 560 kN
Z2 = FV / (LAM * Q)                     # 944.6 kN
F1 = FV + P * Z1
F2 = LAM * Z2


def sn(z):
    if z <= Z1:
        return FV + P * z
    if z <= Z2:
        return F1 + (F2 - F1) * (z - Z1) / (Z2 - Z1)
    return LAM * z


def curve(job):
    pts = []
    for r in csv.DictReader(open('results_flange/flange_curve_%s.csv' % job)):
        f = float(r['bolt_force_kN_SF1'])
        if f > 0:
            pts.append((float(r['Z_kN']), f))
    return sorted(set(pts))


ten, com = curve('FL_TENSION'), curve('FL_COMPRESSION')
tenf, comf = curve('FL_TENSION_fine'), curve('FL_COMPRESSION_fine')
fe = sorted(set(com + ten))
fef = sorted(set(comf + tenf))


def fe_at(z, data=fe):
    for i in range(len(data) - 1):
        if data[i][0] <= z <= data[i + 1][0]:
            t = (z - data[i][0]) / (data[i + 1][0] - data[i][0]) if data[i + 1][0] > data[i][0] else 0
            return data[i][1] + t * (data[i + 1][1] - data[i][1])
    return float('nan')


with open('results_flange/schmidt_neuper.csv', 'w') as f:
    f.write('Z_kN,bolt_force_SN_kN,bolt_force_FE_kN,bolt_force_FE_fine_kN\n')
    for z in range(-1000, 1501, 50):
        f.write('%d,%.1f,%.1f,%.1f\n' % (z, sn(z), fe_at(z), fe_at(z, fef)))

fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.13, right=0.95, top=0.80, bottom=0.17)
zz = [z * 10.0 for z in range(-100, 151)]
ax.plot(zz, [sn(z) for z in zz], color=GREY, lw=3.5, zorder=2)
ax.plot([p_[0] for p_ in fe], [p_[1] for p_ in fe], color=BLUE, lw=3.5, zorder=3)
ax.plot([p_[0] for p_ in fef][::4], [p_[1] for p_ in fef][::4], 'o', color=BLUE, ms=8, mfc='white', mew=2, zorder=4)
ax.axhline(FV, color=INK2, lw=1, ls=(0, (4, 4)), zorder=1)
ax.text(-980, FV + 25, 'preload 1680 kN', fontsize=13, color=INK2)
ax.text(1000, 2900, 'Schmidt-Neuper\n(hand method)', fontsize=15, color=INK2, fontweight='bold', ha='right')
ax.text(1540, 1480, 'Abaqus\n(line: normal mesh,\ncircles: fine mesh)', fontsize=15, color=BLUE, fontweight='bold', ha='right', va='bottom')
ax.annotate('flange starts to open', (750, fe_at(750)), xytext=(150, 2250), fontsize=13.5, color=INK,
            arrowprops=dict(arrowstyle='-', color=INK2, lw=1.2))
z0 = 1500.0
ax.annotate('', xy=(z0 - 15, fe_at(z0)), xytext=(z0 - 15, sn(z0)), arrowprops=dict(arrowstyle='<->', color=RED, lw=2))
ax.text(z0 - 40, 0.5 * (fe_at(z0) + sn(z0)), '%.0f %%\nlower' % (100 * (sn(z0) - fe_at(z0)) / sn(z0)), color=RED,
        fontsize=14, fontweight='bold', ha='right', va='center')
ax.set_xlim(-1050, 1560); ax.set_ylim(1400, 3400)
ax.set_xlabel('Wall force per bolt segment Z (kN)   (minus = compression)', fontsize=15)
ax.set_ylabel('Bolt force (kN)', fontsize=15)
ax.grid(color=GRID, lw=1); ax.set_axisbelow(True)
fig.text(0.04, 0.955, 'How much of the tower load reaches the bolt?', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, 'Much less than the hand method says.', fontsize=25, fontweight='bold', color=BLUE)
fig.text(0.04, 0.85, 'Bolted L-flange of a 6 m monopile / transition piece (M64 bolts, preload 1680 kN), one-bolt\n'
         'segment in Abaqus with contact and preload, against the Schmidt-Neuper method.', fontsize=14, color=INK2)
fig.text(0.04, 0.035, 'While the flanges stay closed, the bolt feels only %.1f %% of the wall force (hand method: %.0f %%).\n'
         'Geometry and Schmidt-Neuper values: Madsen et al. (2017). Perfect flange, no gaps. Fine mesh within 0.2 %%.'
         % (100 * (fe_at(120) - FV) / 120.0, 100 * P), fontsize=12.5, color=INK2)
fig.savefig(os.path.join(OUT, 'chart_flange_ltf.png'))
plt.close(fig)
print('lambda %.3f Z_I %.1f Z_II %.1f F_I %.1f F_II %.1f' % (LAM, Z1, Z2, F1, F2))
for z in (-1000, 300, Z1, Z2, 1200, 1500):
    print('Z %7.1f  SN %7.1f  FE %7.1f  fine %7.1f' % (z, sn(z), fe_at(z), fe_at(z, fef)))


# ---------------- S4: tapered gap before preload (tension, normal mesh) ----------------
ORANGE = '#e8710a'
gaps = [('FL_GAP_OUT_2', 'gap 2 mm at the shell side', ORANGE, '-'), ('FL_GAP_OUT_1', 'gap 1 mm at the shell side', ORANGE, '--'),
        ('FL_TENSION', 'perfect flange (no gap)', INK, '-'),
        ('FL_GAP_IN_1', 'gap 1 mm at the flange tip', BLUE, '--'), ('FL_GAP_IN_2', 'gap 2 mm at the flange tip', BLUE, '-')]
cur = {j: [p_ for p_ in curve(j) if p_[0] >= 0] for j, _, _, _ in gaps}
base = fe_at(1500.0, cur['FL_TENSION']) - FV
with open('results_flange/gap_summary.csv', 'w') as f:
    f.write('job,bolt_force_Z1500_kN,increase_0_to_1500_kN,increase_vs_perfect_pct\n')
    for j, _, _, _ in gaps:
        d = fe_at(1500.0, cur[j]) - FV
        f.write('%s,%.1f,%.1f,%.1f\n' % (j, fe_at(1500.0, cur[j]), d, 100 * (d / base - 1)))
fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.13, right=0.95, top=0.80, bottom=0.17)
for j, lab, col, ls in gaps:
    ax.plot([p_[0] for p_ in cur[j]], [p_[1] for p_ in cur[j]], color=col, lw=3.0, ls=ls)
    d = fe_at(1500.0, cur[j]) - FV
    txt = 'no gap' if j == 'FL_TENSION' else '%+.0f %%' % (100 * (d / base - 1))
    ax.text(1515, fe_at(1500.0, cur[j]), txt, color=col if j != 'FL_TENSION' else INK, fontsize=13.5,
            fontweight='bold', va='center')
ax.axhline(FV, color=INK2, lw=1, ls=(0, (4, 4)))
ax.text(20, FV - 35, 'preload 1680 kN', fontsize=13, color=INK2, va='top')
from matplotlib.lines import Line2D
ax.legend([Line2D([], [], color=c, lw=3, ls=s) for _, _, c, s in gaps], [l for _, l, _, _ in gaps], loc='upper left',
          frameon=False, fontsize=13.5)
ax.set_xlim(0, 1680); ax.set_ylim(1600, 2850)
ax.set_xlabel('Wall force per bolt segment Z (kN)', fontsize=15)
ax.set_ylabel('Bolt force (kN)', fontsize=15)
ax.grid(color=GRID, lw=1); ax.set_axisbelow(True)
fig.text(0.04, 0.955, 'A 2 mm gap in the flange changes', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, 'the extra bolt load by up to 16 %.', fontsize=25, fontweight='bold', color=ORANGE)
fig.text(0.04, 0.85, 'Same flange segment as before, but one flange starts tilted (a wedge-shaped gap) before the\n'
         'bolt is tightened. Labels: change of the extra bolt force (0 to 1500 kN) against the perfect flange.',
         fontsize=14, color=INK2)
fig.text(0.04, 0.035, 'Gap at the shell side: the flanges touch at the flange tip, so the bolt is pried more. Gap at the flange tip:\n'
         'the opposite. Elastic steel, tension only. Coarse-mesh check (2 mm, shell side): within 0.5 %.',
         fontsize=12.5, color=INK2)
fig.savefig(os.path.join(OUT, 'chart_flange_gap.png'))
plt.close(fig)
for row in open('results_flange/gap_summary.csv'):
    print(row.strip())
