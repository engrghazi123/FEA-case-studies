"""Charts for Case 03 steps 3, 6 and 7 (IEA 15 MW tower). Python 3 + matplotlib.
Reads only the result tables written by the Abaqus scripts.
Usage: python make_iea_step3_6_7_charts.py <Case03 folder> <output folder>
Writes chart_iea_weld_depressions.png, chart_iea_door.png, chart_iea_checks.png."""
import csv, glob, os, re, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root = sys.argv[1] if len(sys.argv) > 1 else '.'
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(root, 'figures')
os.makedirs(out, exist_ok=True)
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
BLUE, LBLUE, GREY, RED, ORANGE = '#257de0', '#7fb2ee', '#9c9c9c', '#ec4647', '#e08a25'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 15, 'axes.edgecolor': '#b0b0b0',
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})
NEED = 1.35 * 1.1
M = '−'


def peaks(folder):
    """LPF_max of every finished run in <folder>/nonlinear_results_*.csv (later files win)."""
    d = {}
    for f in sorted(glob.glob(os.path.join(root, folder, 'nonlinear_results_*.csv'))):
        for r in csv.DictReader(open(f)):
            v = float(r['LPF_max'])
            if v > 0:
                d[r['job']] = v
    return d


P = {}
for f in ['results_step2', 'results_step3', 'results_step6']:
    P.update(peaks(f))
# The two step-3 runs that stopped in increment 1 were re-run with the suffix r: use the re-runs.
P['GMNA_DIST'] = P['GMNA_DISTr']
P['GMNIA_M1_pA_DIST'] = P['GMNIA_M1_pA_DISTr']
P['GMNIA_M1_pA_m100'] = P['GMNIA_M1_pA_m100r']
assert abs(P['GMNIA_M1_pA'] - 1.3420) < 1e-4 and abs(P['GMNIA_W_ALL_A'] - 1.2712) < 1e-4


def pct(a, b):
    return 100.0 * (a / b - 1.0)


def title(fig, l1, l2, sub, c2=BLUE):
    fig.text(0.05, 0.955, l1, fontsize=27, weight='bold', color=INK, va='top')
    if l2:
        fig.text(0.05, 0.915, l2, fontsize=27, weight='bold', color=c2, va='top')
    fig.text(0.05, 0.865, sub, fontsize=15, color=INK2, va='top', linespacing=1.4)


# ---------------- Chart 1: weld depressions (step 6) ----------------
groups = [
    ('Harsh load (all at the top)', [
        ('Perfect tower (GMNA)', P['GMNA'], INK),
        ('Buckling-shape dent, class A', P['GMNIA_M1_pA'], BLUE),
        ('Weld dent at every weld, A', P['GMNIA_W_ALL_A'], LBLUE),
        ('Weld dent at one weld (119 m), A', P['GMNIA_W_CRIT_A'], LBLUE),
        ('Buckling-shape dent, class C', P['GMNIA_M1_pC'], RED),
        ('Weld dent at every weld, C', P['GMNIA_W_ALL_C'], '#f39a9a')]),
    ('Wind spread along the height', [
        ('Perfect tower (GMNA)', P['GMNA_DIST'], INK),
        ('Buckling-shape dent, class A', P['GMNIA_M1_pA_DIST'], BLUE),
        ('Weld dent at every weld, A', P['GMNIA_W_ALL_A_DIST'], LBLUE),
        ('Weld dent at one weld (106 m), A', P['GMNIA_W_CRIT_A_DIST'], LBLUE),
        ('Weld dent at every weld, C', P['GMNIA_W_ALL_C_DIST'], '#f39a9a')]),
]
fig = plt.figure(figsize=(10.8, 13.5), dpi=100)
title(fig, 'A dent at every weld gives almost', 'the same strength as the buckling-shape dent',
      'IEA 15 MW tower, Abaqus GMNIA. Two ways to build the code dent (EN 1993-1-6, class A or C),\n'
      'two load shapes with the same 415 MNm base moment. Peak load factor of each run.')
axes = [fig.add_axes([0.40, 0.49, 0.55, 0.29]), fig.add_axes([0.40, 0.165, 0.55, 0.245])]
for ax, (gname, rows) in zip(axes, groups):
    y = list(range(len(rows)))[::-1]
    for yi, (lab, v, c) in zip(y, rows):
        ax.barh(yi, v, height=0.62, color=c, zorder=2)
        ok = v >= NEED
        ax.text(v - 0.03, yi, '%.3f' % v, ha='right', va='center', fontsize=14, weight='bold', color='white', zorder=3)
        ax.text(max(v, NEED) + 0.04, yi, 'passes' if ok else 'fails', ha='left', va='center', fontsize=13,
                color=BLUE if ok else RED)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], fontsize=14, color=INK2)
    ax.tick_params(axis='y', length=0)
    ax.axvline(NEED, color=INK2, lw=1.5, ls=(0, (6, 4)), zorder=0)
    ax.set_xlim(0, 2.25)
    ax.grid(axis='x', color=GRID, zorder=0)
    ax.set_axisbelow(True)
    ax.set_title(gname, loc='left', fontsize=17, color=INK, pad=10, x=-0.636)
axes[0].text(NEED + 0.02, 5.75, 'needed 1.485', fontsize=13, color=INK2)
axes[1].set_xlabel('Peak load factor', fontsize=15, color=INK)
d1 = pct(P['GMNIA_W_ALL_A'], P['GMNIA_M1_pA'])
d2 = pct(P['GMNIA_W_ALL_A_DIST'], P['GMNIA_M1_pA_DIST'])
d3 = pct(P['GMNIA_W_ALL_C'], P['GMNIA_M1_pC'])
fig.text(0.05, 0.085, 'Weld dent at every weld vs buckling-shape dent: %s%.1f %% (harsh, A), %s%.1f %% (harsh, C), +%.1f %% (wind, A).'
         % (M, -d1, M, -d3, d2), fontsize=13, color=INK2)
fig.text(0.05, 0.035, 'Simplified load cases from published maxima (NREL/TP-5000-75698); not a full design load set\n'
         'and not a verdict on the IEA design. Weld dent: axisymmetric inward shape (Rotter & Teng 1989).',
         fontsize=12, color=INK2, linespacing=1.4)
fig.savefig(os.path.join(out, 'chart_iea_weld_depressions.png'))
plt.close(fig)

# ---------------- Chart 2: door opening (step 7, linear; mesh study L6 + L21) ----------------
D = {r['job']: r for r in csv.DictReader(open(os.path.join(root, 'results_step7_LA', 'door_la_mesh_study.csv')))}
S = {k: float(r['mises_max_MPa']) for k, r in D.items()}
nominal = float(D['NODOOR_LA']['mean_no_door_MPa'])
rows = [('No door', S['NODOOR_LA'], GREY),
        ('Door, no frame\nedge elements 40 mm', S['DOOR_LA'], RED),
        ('Door, no frame\n20 mm', S['DOOR_LA_fine'], '#f06e6e'),
        ('Door, no frame\n10 mm', S['DOOR_LA_fine4'], '#f39a9a'),
        ('Door with a frame\n40 mm', S['DOORFR_LA'], BLUE),
        ('Door with a frame\n20 mm', S['DOORFR_LA_fine'], LBLUE)]
fig = plt.figure(figsize=(10.8, 13.5), dpi=100)
title(fig, 'A door frame takes about a quarter', 'off the peak stress at the door',
      'IEA 15 MW tower, door 1.3 m x 2.6 m at 3.5 m above the tower base, on the compressed side.\n'
      'Linear analysis (LA), characteristic load, spread wind. Highest von Mises stress at the door.')
ax = fig.add_axes([0.36, 0.31, 0.58, 0.46])
y = list(range(len(rows)))[::-1]
for yi, (lab, v, c) in zip(y, rows):
    ax.barh(yi, v, height=0.6, color=c, zorder=2)
    ax.text(v - 8, yi, '%.0f MPa' % v, ha='right', va='center', fontsize=15, weight='bold', color='white', zorder=3)
    ax.text(max(v, 345) + 10, yi, '%.2f x' % (v / nominal), ha='left', va='center', fontsize=14, color=INK2)
ax.set_yticks(y)
ax.set_yticklabels([r[0] for r in rows], fontsize=14, color=INK2)
ax.tick_params(axis='y', length=0)
ax.axvline(345, color=RED, lw=1.5, ls=(0, (6, 4)), zorder=0)
ax.text(347, len(rows) - 0.55, 'yield 345 MPa', fontsize=13, color=RED)
ax.set_xlim(0, 520)
ax.set_xlabel('Highest von Mises stress at the door (MPa)', fontsize=15, color=INK)
ax.grid(axis='x', color=GRID, zorder=0)
ax.set_axisbelow(True)
red40 = 100 * (1 - S['DOORFR_LA'] / S['DOOR_LA'])
red20 = 100 * (1 - S['DOORFR_LA_fine'] / S['DOOR_LA_fine'])
red = red20
fig.text(0.05, 0.175, 'Numbers after the bars: peak stress / mean stress at the same place without a door (%.1f MPa).\n'
         'Same mesh, the frame lowers the peak by %.0f %% (40 mm) and %.0f %% (20 mm). Halving the edge elements\n'
         'raises the bare-door peak by %.1f %% and then %.1f %%: it is still creeping up (SCF about 3).'
         % (nominal, red40, red20, 100 * (S['DOOR_LA_fine'] / S['DOOR_LA'] - 1),
            100 * (S['DOOR_LA_fine4'] / S['DOOR_LA_fine'] - 1)), fontsize=13, color=INK2, linespacing=1.45)
fig.text(0.05, 0.065, 'Door and frame are ASSUMED (the IEA reference design has no door). Linear analysis only:\n'
         'stresses above yield mean local yielding in reality. Buckling (GMNIA, spread wind, class A weld dents):\n'
         'bare door -3.2 %, door with a frame 0.0 % compared with no door.', fontsize=12, color=INK2, linespacing=1.45)
fig.savefig(os.path.join(out, 'chart_iea_door.png'))
plt.close(fig)

# ---------------- Chart 3: checks (steps 3 and 5) ----------------
lba = {}
for r in csv.DictReader(open(os.path.join(root, 'results_step1', 'lba_results.csv'))):
    if r['mode'] == '1':
        lba[r['mesh_factor']] = float(r['eigenvalue'])
lba_dist_m100 = float(re.search(r'LBA_DIST_m100 .*?R_cr ([\d.]+)',
                                open(os.path.join(root, 'step2_results_summary.txt')).read()).group(1))
lba_dist = 5.9464
checks = [
    ('Finer mesh (516 200 el.): LBA', pct(lba['1.0'], lba['0.75']), 'mesh'),
    ('Finer mesh: GMNA', pct(P['GMNA_m100'], P['GMNA']), 'mesh'),
    ('Finer mesh: GMNIA, dent A', pct(P['GMNIA_M1_pA_m100'], P['GMNIA_M1_pA']), 'mesh'),
    ('Finer mesh: LBA, spread wind', pct(lba_dist_m100, lba_dist), 'mesh'),
    ('Dent flipped: class A', pct(P['GMNIA_M1_mA'], P['GMNIA_M1_pA']), 'sign'),
    ('Dent flipped: class B', pct(P['GMNIA_M1_mB'], P['GMNIA_M1_pB']), 'sign'),
    ('Dent flipped: class C', pct(P['GMNIA_M1_mC'], P['GMNIA_M1_pC']), 'sign'),
]
other = [('Spread wind instead of harsh load: GMNIA, dent A', pct(P['GMNIA_M1_pA_DIST'], P['GMNIA_M1_pA']))]
fig = plt.figure(figsize=(10.8, 13.5), dpi=100)
title(fig, 'Mesh and dent direction change', 'the answer by less than 1 %',
      'IEA 15 MW tower, Abaqus. Change of the load factor compared with the main runs\n'
      '(mesh 0.75 = 294 096 elements, dent pointing outward).')
ax = fig.add_axes([0.45, 0.33, 0.48, 0.44])
y = list(range(len(checks)))[::-1]
for yi, (lab, v, k) in zip(y, checks):
    c = BLUE if k == 'mesh' else ORANGE
    ax.barh(yi, v, height=0.6, color=c)
    ax.text(v + (0.05 if v >= 0 else -0.05), yi, ('+' if v >= 0 else M) + '%.2f %%' % abs(v),
            ha='left' if v >= 0 else 'right', va='center', fontsize=14, color=INK)
ax.set_yticks(y)
ax.set_yticklabels([c[0] for c in checks], fontsize=14, color=INK2)
ax.tick_params(axis='y', length=0)
ax.axvline(0, color=INK2, lw=1)
ax.set_xlim(-1.6, 1.6)
ax.set_xlabel('Change of the load factor (%)', fontsize=15, color=INK)
ax.grid(axis='x', color=GRID)
ax.set_axisbelow(True)
fig.text(0.05, 0.25, 'Blue: finer mesh.  Orange: dent pointing inward instead of outward.', fontsize=14, color=INK2)
fig.text(0.05, 0.19, 'For comparison, the load SHAPE matters much more:', fontsize=15, color=INK, weight='bold')
fig.text(0.05, 0.155, '%s:  +%.0f %%' % other[0], fontsize=15, color=BLUE)
fig.text(0.05, 0.065, 'Linear checks (step 1): base reactions equal the applied loads within 0.005 %; top deflection\n'
         'within 0.8 % of beam theory; tower mass 853.5 t (NREL report: 860 t).', fontsize=12, color=INK2,
         linespacing=1.45)
fig.savefig(os.path.join(out, 'chart_iea_checks.png'))
plt.close(fig)

for k in ['GMNA', 'GMNIA_M1_pA', 'GMNIA_W_ALL_A', 'GMNIA_W_CRIT_A', 'GMNIA_M1_pC', 'GMNIA_W_ALL_C', 'GMNA_DIST',
          'GMNIA_M1_pA_DIST', 'GMNIA_W_ALL_A_DIST', 'GMNIA_W_CRIT_A_DIST', 'GMNIA_W_ALL_C_DIST']:
    print('%-22s %.4f' % (k, P[k]))
print('weld vs mode: %.2f %% (A harsh), %.2f %% (C harsh), %.2f %% (A wind)' % (d1, d3, d2))
print('door', S, 'nominal', nominal, 'frame reduction %.1f %%' % red)
for c in checks + [(o[0], o[1], '') for o in other]:
    print('%-50s %+.2f %%' % (c[0], c[1]))
