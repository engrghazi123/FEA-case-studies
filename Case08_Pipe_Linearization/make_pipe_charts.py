"""Charts for Case 08 (stress linearization through a thick pipe wall). Python 3 + matplotlib.
Usage: python make_pipe_charts.py     (in the Case08_Pipe_Linearization folder, after the laptop runs)
Writes figures/chart_pipe_elements_through_wall.png and figures/chart_pipe_linearization.png"""
import csv, math, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT = 'figures'
os.makedirs(OUT, exist_ok=True)
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
BLUE, GREY, RED, ORANGE = '#257de0', '#9c9c9c', '#ec4647', '#e08a25'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 15, 'axes.edgecolor': '#b0b0b0',
                     'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.spines.top': False, 'axes.spines.right': False})
res = [r for r in csv.DictReader(open('results_pipe/pipe_results.csv')) if r['status'] == 'OK']
paths = list(csv.DictReader(open('results_pipe/pipe_paths.csv')))
P, A = 100.0, 100.0

# ---------------- Chart 1: error of Pm + Pb (inner surface) vs elements through the wall ----------------
fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.13, right=0.95, top=0.80, bottom=0.17)
ax.axhspan(-1, 1, color='#eef4fc', zorder=0)
ax.axhline(0, color=INK, lw=1.2, zorder=1)
styles = {'1.20': ':', '1.50': '-', '2.00': '--'}
for el, col in (('CAX8', BLUE), ('CAX4', RED)):
    for ba in ('1.20', '1.50', '2.00'):
        pts = sorted([(int(r['n_through']), 100 * (float(r['PmPb_mises_in_FE']) - float(r['PmPb_mises_in_exact']))
                       / float(r['PmPb_mises_in_exact'])) for r in res if r['element'] == el and r['b_over_a'] == ba])
        ax.plot([p[0] for p in pts], [p[1] for p in pts], styles[ba], marker='o', color=col, lw=2.5, ms=9,
                mec='white', mew=1.5, zorder=3)
ax.text(16.5, 0.5, '8-node elements (CAX8)', color=BLUE, fontsize=15, fontweight='bold', ha='right', va='bottom')
ax.text(16.5, -6.0, '4-node elements (CAX4)', color=RED, fontsize=15, fontweight='bold', ha='right')
ax.text(2.3, 1.35, '±1 % band', fontsize=12.5, color=BLUE)
ax.text(1.05, -27.0, 'line style = wall thickness:  dotted b/a = 1.2,  solid 1.5,  dashed 2.0',
        fontsize=12.5, color=INK2)
ax.annotate('1 element: the bending is not seen at all,\nso membrane + bending is too LOW (unsafe)',
            (1, -17.2), xytext=(1.45, -21.5), fontsize=13.5, color=RED, arrowprops=dict(arrowstyle='-', color=RED, lw=1.2))
ax.set_xscale('log', base=2)
ax.set_xticks([1, 2, 4, 8, 16]); ax.set_xticklabels(['1', '2', '4', '8', '16'])
ax.set_xlim(0.85, 19); ax.set_ylim(-28, 4)
ax.set_xlabel('Elements through the wall', fontsize=15)
ax.set_ylabel('Error of membrane + bending stress (%)', fontsize=15)
ax.grid(axis='y', color=GRID, lw=1); ax.set_axisbelow(True)
fig.text(0.04, 0.955, 'How many elements through the wall?', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, '8-node: 2 to 4 are enough. 4-node: 8 to 16.', fontsize=25, fontweight='bold', color=BLUE)
fig.text(0.04, 0.85, 'Thick pipe under internal pressure, Abaqus (axisymmetric). The stress through the wall is split into\n'
         'membrane + bending + peak (ASME VIII-2 Annex 5-A) and compared with the exact Lamé values.', fontsize=14,
         color=INK2)
fig.text(0.04, 0.035, 'Error of the von Mises stress of membrane + bending at the inner surface (what the code limit is\n'
         'checked against). The membrane part alone was exact in all 30 runs: it is just force balance.',
         fontsize=12.5, color=INK2)
fig.savefig(os.path.join(OUT, 'chart_pipe_elements_through_wall.png'))
plt.close(fig)

# ---------------- Chart 2: the split itself (b/a = 2, CAX8 with 8 elements) ----------------
job = 'PIPE_ba200_CAX8_n08'
row = [r for r in res if r['job'] == job][0]
pts = sorted([(float(p['r_mm']), float(p['s_th_FE']), float(p['s_th_exact'])) for p in paths if p['job'] == job])
a, b = A, 2.0 * A
t = b - a
K = P * a * a / (b * b - a * a)
rr = [a + t * k / 200.0 for k in range(201)]
hm, hb = float(row['hoop_m_FE']), float(row['hoop_b_FE'])
fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.13, right=0.95, top=0.80, bottom=0.17)
ax.plot(rr, [K * (1 + b * b / (r * r)) for r in rr], color=GREY, lw=4, zorder=2)
ax.plot([p[0] for p in pts], [p[1] for p in pts], 'o', color=BLUE, ms=9, mec='white', mew=1.5, zorder=4)
ax.plot([a, b], [hm + hb, hm - hb], color=ORANGE, lw=3, zorder=3)
ax.plot([a, b], [hm, hm], color=INK, lw=2, ls=(0, (6, 4)), zorder=3)
ax.fill_between([a, a + 0.5], [hm + hb] * 2, [K * (1 + b * b / (a * a))] * 2, color=RED, alpha=0.0)
ax.annotate('', xy=(a + 1.5, K * (1 + b * b / (a * a))), xytext=(a + 1.5, hm + hb),
            arrowprops=dict(arrowstyle='<->', color=RED, lw=2))
ax.annotate('peak %.1f MPa' % (K * (1 + b * b / (a * a)) - hm - hb), (a + 1.5, 0.5 * (K * (1 + b * b / (a * a)) + hm + hb)),
            xytext=(113, 163), color=RED, fontsize=14, fontweight='bold', arrowprops=dict(arrowstyle='-', color=RED, lw=1.2))
ax.text(103, hm - 9.5, 'membrane %.2f MPa\n= p a / t (exact %.2f)' % (hm, P * a / t), fontsize=14, color=INK)
ax.text(122, 140, 'membrane + bending\n(straight line)', fontsize=14, color=ORANGE, fontweight='bold')
ax.text(150, 152, 'exact Lamé (grey)\nAbaqus CAX8, 8 elements (dots)', fontsize=14, color=INK2)
ax.set_xlim(a - 3, b + 3); ax.set_ylim(55, 175)
ax.set_xticks([100, 125, 150, 175, 200]); ax.set_xticklabels(['100\ninner', '125', '150', '175', '200\nouter'])
ax.set_xlabel('Radius r (mm)', fontsize=15)
ax.set_ylabel('Hoop stress (MPa)', fontsize=15)
ax.grid(axis='y', color=GRID, lw=1); ax.set_axisbelow(True)
fig.text(0.04, 0.955, 'Membrane + bending + peak:', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, 'what a pressure-vessel code checks.', fontsize=25, fontweight='bold', color=BLUE)
fig.text(0.04, 0.85, 'Thick pipe (b/a = 2) under 100 MPa internal pressure. The curved hoop stress is replaced by a\n'
         'constant part (membrane) and a straight-line part (bending); what is left is the peak.', fontsize=14,
         color=INK2)
fig.text(0.04, 0.035, 'Membrane %.2f (exact %.2f), bending %.3f (exact %.3f), peak %.2f (exact %.2f) MPa. Code limits apply\n'
         'to membrane and to membrane + bending; the peak counts only for fatigue.'
         % (hm, float(row['hoop_m_exact']), hb, float(row['hoop_b_exact']), float(row['peak_FE']),
            float(row['peak_exact'])), fontsize=12.5, color=INK2)
fig.savefig(os.path.join(OUT, 'chart_pipe_linearization.png'))
plt.close(fig)
print('charts written')
