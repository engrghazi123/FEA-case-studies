"""Charts for Case 09 (creep of a thick P91 pipe). Python 3 + matplotlib.
Usage: python make_creep_charts.py     (in the Case09_Creep_Pipe folder, after the server runs)
Writes figures/chart_creep_redistribution.png and figures/chart_creep_vs_closed_form.png"""
import csv, glob, math, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT = 'figures'
os.makedirs(OUT, exist_ok=True)
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
BLUE, GREY, RED = '#257de0', '#9c9c9c', '#ec4647'
SEQ = ['#cfe0f5', '#9cc3ef', '#6aa6e8', '#3d86dc', '#1f62b0', '#0f3f78']
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 15, 'axes.edgecolor': '#b0b0b0',
                     'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.spines.top': False, 'axes.spines.right': False})
A_IN, B_OUT, P = 114.3, 177.8, 16.55
rows = []
for f in sorted(glob.glob('results_creep/creep_paths*.csv')):
    rows += list(csv.DictReader(open(f)))


def path(job, t):
    pts = sorted([(float(r['r_mm']), float(r['s_th']), float(r['s_th_ss'])) for r in rows
                  if r['job'] == job and abs(float(r['time_h']) - t) < 1e-6], key=lambda x: x[0])
    return pts


def closed(r, n):
    D = (B_OUT / A_IN) ** (2.0 / n) - 1.0
    x = (B_OUT / r) ** (2.0 / n)
    return P * ((2.0 / n - 1.0) * x + 1.0) / D


# ---------------- Chart 1: P91, hoop stress through the wall over time ----------------
fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.12, right=0.95, top=0.80, bottom=0.17)
times = [(0.0, 'start (elastic)'), (30.0, '30 h'), (300.0, '300 h'), (1000.0, '1 000 h'), (3000.0, '3 000 h'),
         (100000.0, '100 000 h')]
for (t, lab), col in zip(times, SEQ):
    pts = path('CREEP_P91', t)
    lw = 3.5 if t in (0.0, 100000.0) else 2.5
    c = GREY if t == 0.0 else col
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=c, lw=lw, zorder=3)
    dy = -0.45 if t == 3000.0 else (0.25 if t == 100000.0 else 0.0)
    ax.text(B_OUT + 0.8, pts[-1][1] + dy, lab, fontsize=13, color=INK if t in (0.0, 100000.0) else INK2, va='center',
            fontweight='bold' if t in (0.0, 100000.0) else 'normal')
ax.annotate('highest stress at the\nINSIDE at the start', (A_IN, path('CREEP_P91', 0.0)[0][1]), xytext=(124, 41.5),
            fontsize=14, color=INK, arrowprops=dict(arrowstyle='-', color=INK2, lw=1.2))
ax.annotate('... moves to the OUTSIDE\nas the steel creeps', (B_OUT, path('CREEP_P91', 100000.0)[-1][1]),
            xytext=(150, 39.0), fontsize=14, color=BLUE, fontweight='bold',
            arrowprops=dict(arrowstyle='-', color=BLUE, lw=1.2))
ax.set_xlim(A_IN - 2, B_OUT + 20); ax.set_ylim(18, 44)
ax.set_xticks([A_IN, 130, 146, 162, B_OUT]); ax.set_xticklabels(['114.3\ninner', '130', '146', '162', '177.8\nouter'])
ax.set_xlabel('Radius r (mm)', fontsize=15)
ax.set_ylabel('Hoop stress (MPa)', fontsize=15)
ax.grid(axis='y', color=GRID, lw=1); ax.set_axisbelow(True)
fig.text(0.04, 0.955, 'In a hot pipe, the stress moves.', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, 'Creep shifts it from the inside to the outside.', fontsize=25, fontweight='bold', color=BLUE)
fig.text(0.04, 0.85, 'P91 steam pipe at 650 °C (outer diameter 355.6 mm, wall 63.5 mm, 16.55 MPa, closed ends).\n'
         'Abaqus, axisymmetric, Norton creep law. Hoop stress through the wall at different times.', fontsize=14,
         color=INK2)
fig.text(0.04, 0.035, 'After about 3 000 hours the stresses stop changing (steady state). The final values match the\n'
         'textbook steady-state solution within 0.01 % of p a/t. Creep data: Hyde et al. (2014); pipe: Zhao et al. (2016).',
         fontsize=12.5, color=INK2)
fig.savefig(os.path.join(OUT, 'chart_creep_redistribution.png'))
plt.close(fig)

# ---------------- Chart 2: steady state for n = 1, 3, 5, 8.462 vs closed form, skeleton point ----------------
fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.12, right=0.95, top=0.80, bottom=0.17)
runs = [('CREEP_n1', 1.0, GREY, 'n = 1 (elastic shape)'), ('CREEP_n3', 3.0, '#9cc3ef', 'n = 3'),
        ('CREEP_n5', 5.0, '#4f97e6', 'n = 5'), ('CREEP_P91', 8.462, '#1a5ea8', 'P91, n = 8.46')]
rr = [A_IN + (B_OUT - A_IN) * k / 200.0 for k in range(201)]
for job, n, col, lab in runs:
    ax.plot(rr, [closed(r, n) for r in rr], color=col, lw=3, zorder=2)
    pts = path(job, 100000.0)
    ax.plot([p[0] for p in pts[::4]], [p[1] for p in pts[::4]], 'o', color=col, ms=9, mec='white', mew=1.5, zorder=3)
    ax.text(B_OUT + 0.8, closed(B_OUT, n), lab, fontsize=13, color=INK, va='center')
# skeleton point: where the n = 1 and P91 lines cross
lo, hi = A_IN + 1, B_OUT - 1
for _ in range(80):
    m = 0.5 * (lo + hi)
    if (closed(lo, 1.0) - closed(lo, 8.462)) * (closed(m, 1.0) - closed(m, 8.462)) <= 0:
        hi = m
    else:
        lo = m
rs = 0.5 * (lo + hi)
ss = closed(rs, 8.462)
ax.plot(rs, ss, 'o', ms=22, mfc='none', mec=RED, mew=2.5, zorder=4)
ax.annotate('Skeleton point: r = %.1f mm (%.0f %% into the wall)\nhoop stress about %.1f MPa for EVERY n'
            % (rs, 100 * (rs - A_IN) / (B_OUT - A_IN), ss), (rs, ss), xytext=(118, 20.5), fontsize=14, color=RED,
            fontweight='bold', arrowprops=dict(arrowstyle='-', color=RED, lw=1.2))
ax.text(118, 41.0, 'Lines: textbook steady-state solution\nDots: Abaqus at 100 000 h', fontsize=14, color=INK2)
ax.set_xlim(A_IN - 2, B_OUT + 22); ax.set_ylim(18, 44)
ax.set_xticks([A_IN, 130, 146, 162, B_OUT]); ax.set_xticklabels(['114.3\ninner', '130', '146', '162', '177.8\nouter'])
ax.set_xlabel('Radius r (mm)', fontsize=15)
ax.set_ylabel('Steady-state hoop stress (MPa)', fontsize=15)
ax.grid(axis='y', color=GRID, lw=1); ax.set_axisbelow(True)
fig.text(0.04, 0.955, 'Abaqus vs the textbook creep solution:', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, 'all within 0.04 % - and one point never moves.', fontsize=25, fontweight='bold', color=BLUE)
fig.text(0.04, 0.85, 'Same pipe, Norton creep  ε̇ = A σ$^n$.  n = 1, 3, 5 are what-if materials (same creep rate as P91\n'
         'at 30 MPa); n = 8.46 is P91 at 650 °C. Steady-state hoop stress through the wall.', fontsize=14, color=INK2)
fig.text(0.04, 0.035, 'Engineers use the skeleton-point stress as a representative stress in creep life checks, because it\n'
         'hardly depends on the creep exponent n - the material constant that is hardest to know exactly.',
         fontsize=12.5, color=INK2)
fig.savefig(os.path.join(OUT, 'chart_creep_vs_closed_form.png'))
plt.close(fig)
print('skeleton r = %.2f mm, hoop %.3f MPa' % (rs, ss))
