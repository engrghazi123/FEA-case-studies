"""Charts for Case 07 (perfect cylinder buckling vs the classical value). Python 3 + matplotlib.
Usage: python make_cyl_charts.py      (in the Case07_Cylinder_LBA folder, after run_cyl_lba_laptop.bat)
Writes figures/chart_cyl_vs_classical.png and figures/chart_cyl_mode_cluster.png"""
import csv, math, os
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
rows = [r for r in csv.DictReader(open('results_cyl/cyl_results.csv')) if r['status'] == 'OK']
modes = list(csv.DictReader(open('results_cyl/cyl_modes.csv')))

# ---------------- Chart 1: FE / classical vs r/t, and the mesh study ----------------
fig = plt.figure(figsize=(10.8, 13.5), dpi=100)
ax1 = fig.add_axes([0.12, 0.47, 0.83, 0.30])
ax2 = fig.add_axes([0.12, 0.12, 0.83, 0.25])
for sup, col, lab, xy in (('CLAMPED', BLUE, 'Clamped ends', (400, 1.0150)), ('SIMPLE', GREY, 'Simply supported ends', (400, 0.9850))):
    pts = sorted([(float(r['r_over_t']), float(r['ratio_FE_cl'])) for r in rows
                  if r['supports'] == sup and r['element'] == 'S4' and r['N_per_sqrt_rt'] == '8'])
    ax1.plot([p[0] for p in pts], [p[1] for p in pts], '-o', color=col, lw=3, ms=11, mec='white', mew=2, zorder=3)
    ax1.text(xy[0], xy[1], lab, ha='right', va='center', fontsize=14, color=col, fontweight='bold')
ax1.axhline(1.0, color=INK, lw=1.4, zorder=1)
ax1.axhspan(0.98, 1.02, color='#eef4fc', zorder=0)
ax1.text(52, 1.0165, '±2 % band', fontsize=12.5, color=BLUE)
ax1.set_xscale('log')
ax1.set_xticks([50, 100, 200, 400]); ax1.set_xticklabels(['50', '100', '200', '400'])
ax1.minorticks_off()
ax1.set_xlim(42, 470); ax1.set_ylim(0.965, 1.03)
ax1.set_xlabel('Radius / thickness  r/t', fontsize=15)
ax1.set_ylabel('FE / classical', fontsize=15)
ax1.grid(axis='y', color=GRID, lw=1); ax1.set_axisbelow(True)
ax1.set_title('All 8 cylinders: within 2.5 % of the formula', fontsize=16, color=INK, loc='left', pad=10)

ms = sorted([(int(r['N_per_sqrt_rt']), float(r['ratio_FE_cl'])) for r in rows
             if r['job'].startswith('CYL_rt100_N') and r['element'] == 'S4' and r['supports'] == 'CLAMPED'])
ax2.plot([m[0] for m in ms], [m[1] for m in ms], '-o', color=BLUE, lw=3, ms=11, mec='white', mew=2, zorder=3)
for n, v in ms:
    ax2.annotate('%.4f' % v, (n, v), xytext=(0, 12), textcoords='offset points', ha='center', fontsize=13, color=INK)
lim = 1.0023
ax2.axhline(lim, color=INK2, lw=1.4, ls=(0, (5, 4)))
ax2.text(12.6, lim - 0.0016, 'fine-mesh limit about %.3f\n(error falls as 1/N$^{1.9}$)' % lim, fontsize=12.5,
         color=INK2, ha='right', va='top')
ax2.set_xlim(3, 13); ax2.set_ylim(0.997, 1.019)
ax2.set_xticks([4, 6, 8, 12])
ax2.set_xlabel('Elements per $\\sqrt{rt}$  (r/t = 100, clamped)', fontsize=15)
ax2.set_ylabel('FE / classical', fontsize=15)
ax2.grid(axis='y', color=GRID, lw=1); ax2.set_axisbelow(True)
ax2.set_title('Mesh study: the answer settles at 1.002', fontsize=16, color=INK, loc='left', pad=10)
fig.text(0.04, 0.955, 'Before trusting a shell model,', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, 'check it against the textbook.', fontsize=25, fontweight='bold', color=BLUE)
fig.text(0.04, 0.85, 'Buckling of a perfect steel cylinder under axial compression (Abaqus, linear buckling)\n'
         'against the classical value  σ$_{cl}$ = 0.605 E t / r.   Length L = 10 $\\sqrt{rt}$.', fontsize=14,
         color=INK2)
fig.text(0.04, 0.03, 'Clamped ends give about 1.5 % more than simply supported ends. The element type hardly matters\n'
         '(S4R: 1.0059 vs S4: 1.0055). Checked also with a second solver (CalculiX: 1.0008 on a 6-per-√(rt) mesh).',
         fontsize=12.5, color=INK2)
fig.savefig(os.path.join(OUT, 'chart_cyl_vs_classical.png'))
plt.close(fig)

# ---------------- Chart 2: the cluster of buckling loads (r/t = 100, simply supported) ----------------
job = 'CYL_rt100_N08_SS'
mm = [m for m in modes if m['job'] == job]
seen, pts = set(), []
for m in mm:                                   # each non-ring mode comes twice (same shape turned around the axis)
    key = (m['sigma_cr_MPa'], m['n_circ'])
    if key in seen:
        continue
    seen.add(key)
    pts.append((float(m['ratio_to_cl']), int(m['n_circ']), int(m['axial_halfwaves']), float(m['halfwave_mm'])))
fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.13, right=0.95, top=0.80, bottom=0.17)
for k, (v, n, m_, hw) in enumerate(pts):
    ring = n == 0
    ax.plot(k + 1, v, 'o', color=RED if ring else BLUE, ms=15 if ring else 12, mec='white', mew=2, zorder=3)
    ax.annotate('n = %d' % n, (k + 1, v), xytext=(0, -24 if ring else 14), textcoords='offset points', ha='center',
                va='center', fontsize=13, color=RED if ring else INK, fontweight='bold' if ring else 'normal')
kr = [k for k, p in enumerate(pts) if p[1] == 0][0]
ax.annotate('The ring-shaped buckle of the classical theory:\n%.4f × classical, %d half-waves of %.0f mm\n'
            '(theory 173 mm; the length must hold a whole\nnumber of half-waves: 1000 / 6 = 167 mm)'
            % (pts[kr][0], pts[kr][2], pts[kr][3]), (kr + 1, pts[kr][0]), xytext=(1.0, 1.0072),
            fontsize=13, color=INK, arrowprops=dict(arrowstyle='-', color=INK2, lw=1.2))
ax.axhline(1.0, color=INK, lw=1.4, zorder=1)
ax.text(len(pts) + 0.6, 1.0003, 'classical', fontsize=12.5, color=INK2, ha='right', va='bottom')
ax.set_xlim(0.3, len(pts) + 1.6); ax.set_ylim(0.982, 1.012)
ax.set_xticks(range(1, len(pts) + 1))
ax.set_xlabel('Buckling shape (in order of load)', fontsize=15)
ax.set_ylabel('Critical stress / classical', fontsize=15)
ax.grid(axis='y', color=GRID, lw=1); ax.set_axisbelow(True)
fig.text(0.04, 0.955, 'One load, many buckle shapes.', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, 'That is why cylinders are imperfection-sensitive.', fontsize=25, fontweight='bold', color=BLUE)
fig.text(0.04, 0.85, 'The first %d different buckling shapes of one cylinder (r/t = 100, simply supported ends):\n'
         'all within %.1f %% of each other. n = number of waves around the circumference.'
         % (len(pts), 100 * (pts[-1][0] - pts[0][0]) / pts[0][0]), fontsize=14, color=INK2)
fig.text(0.04, 0.035, 'With so many shapes at almost the same load, a small dent of almost any shape can start buckling\n'
         'early. That is why design codes and GMNIA analyses add imperfections (dents, weld dips) to the model.\n'
         'Each shape with n ≥ 1 appears twice in the solver output (the same shape, turned around the axis).',
         fontsize=12.5, color=INK2)
fig.savefig(os.path.join(OUT, 'chart_cyl_mode_cluster.png'))
plt.close(fig)
print('charts written', len(pts), 'unique modes')
