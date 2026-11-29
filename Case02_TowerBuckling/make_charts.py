"""Charts for the 8-MW tower benchmark report and LinkedIn post.
Reads results_step2/nonlinear_results.csv, results_2024/lba_results.csv (ours) and
data/benchmark_reference_results.csv (paper). Usage: python make_charts.py <case02 folder> <out folder>
"""
import csv, os, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

base = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else '.'
os.makedirs(out, exist_ok=True)

INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
BLUE, GREY, RED = '#257de0', '#9c9c9c', '#ec4647'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 15, 'axes.edgecolor': '#b0b0b0',
                     'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.spines.top': False, 'axes.spines.right': False})

nl = {r['job']: r for r in csv.DictReader(open(os.path.join(base, 'results_step2/nonlinear_results.csv')))}
lba = [r for r in csv.DictReader(open(os.path.join(base, 'results_2024/lba_results.csv')))
       if r['mesh_factor'] == '1.0' and r['mode'] == '1']
lba = {r['load_case']: r for r in lba}

# ---------------- Chart 1: dent depth vs strength (LC1, outward dents) ----------------
jobs = [('GMNA_LC1', 'Perfect tower'), ('GMNIA_LC1_pA', 'Class A dent'),
        ('GMNIA_LC1_pB', 'Class B dent'), ('GMNIA_LC1_pC', 'Class C dent')]
x = [0.0] + [float(nl[j]['SF_used_mm']) for j, _ in jobs[1:]]
y = [float(nl[j]['LPF_max']) for j, _ in jobs]
yp = [float(nl[j]['LPF_ref']) for j, _ in jobs]
perfect = y[0]

fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)   # 1080 x 1350 (LinkedIn portrait)
fig.subplots_adjust(left=0.12, right=0.95, top=0.80, bottom=0.17)
ax.axhline(1.0, color=RED, lw=2, ls=(0, (6, 4)), zorder=1)
ax.text(-0.4, 0.988, 'design load (factor 1.0)', color=RED, ha='left', va='top', fontsize=15)
ax.axhline(1.1, color=RED, lw=1.6, ls=(0, (1.5, 3)), zorder=1)
ax.text(9.3, 1.104, 'code check needs \u2265 1.1  (\u03b3$_{M1}$ = 1.1)', color=RED, ha='right', va='bottom', fontsize=15)
ax.plot(x, yp, 'o', ms=20, mfc='none', mec=GREY, mew=2.2, zorder=2)
ax.plot(x, y, '-o', color=BLUE, lw=3, ms=11, mec='white', mew=2, zorder=3)
for xi, yi, (j, lab) in zip(x, y, jobs):
    loss = '' if xi == 0 else '\n\u2212%.0f %% strength' % (100 * (1 - yi / perfect))
    dent = '' if xi == 0 else ', %.1f mm' % xi
    text = '%s%s\n%.3f%s' % (lab, dent, yi, loss)
    if xi == 0:
        ax.annotate(text, (xi, yi), xytext=(14, 18), textcoords='offset points', fontsize=15, color=INK)
    elif xi < 3:      # class A: label in the free space between the two red lines, with a thin pointer
        ax.annotate(text, (xi, yi), xytext=(4.3, 1.088), textcoords='data', fontsize=15, color=INK,
                    va='top', arrowprops=dict(arrowstyle='-', color=GREY, lw=1.2, shrinkA=4, shrinkB=10))
    elif xi < 6:
        ax.annotate(text, (xi, yi), xytext=(14, 14), textcoords='offset points', fontsize=15, color=INK)
    else:
        ax.annotate(text, (xi, yi), xytext=(-16, -16), textcoords='offset points', fontsize=15, color=INK,
                    va='top', ha='right', fontweight='bold')
ax.set_xlim(-0.6, 9.4)
ax.set_ylim(0.65, 1.3)
ax.set_xlabel('Depth of the dent built into the shell (mm)\nwall thickness at the buckle: 15 mm', fontsize=15)
ax.set_ylabel('Load the tower can carry  (x design load)', fontsize=16)
ax.grid(axis='y', color=GRID, lw=1)
ax.set_axisbelow(True)
fig.text(0.04, 0.955, 'A 7.4 mm dent takes away 30 % of the strength',
         fontsize=26, fontweight='bold', color=INK)
fig.text(0.04, 0.915, '8-MW wind turbine tower segment, nonlinear buckling analysis in Abaqus',
         fontsize=16, color=INK2)
fig.text(0.04, 0.885, 'blue: my results     grey rings: published reference (Sadowski & Seidel 2023)',
         fontsize=15, color=INK2)
fig.text(0.04, 0.045, 'Dent sizes = EN 1993-1-6 fabrication quality classes A (best), B, C. '
         'Dent shape = first buckling mode.\nDifference to the published values: 0.01-0.35 %.',
         fontsize=13, color=INK2)
fig.savefig(os.path.join(out, 'chart_dent_vs_strength.png'))
plt.close(fig)

# ---------------- Chart 2: scorecard, our result vs paper ----------------
rows = [('LBA - linear buckling', 'LC1', float(lba['LC1']['eigenvalue']), float(lba['LC1']['eigenvalue_ref'])),
        ('LBA - linear buckling', 'LC2', float(lba['LC2']['eigenvalue']), float(lba['LC2']['eigenvalue_ref']))]
names = {'MNA': 'MNA - plastic collapse', 'GMNA': 'GMNA - nonlinear, perfect',
         'GMNIA': 'GMNIA - nonlinear, with dent'}
for j in ['MNA_LC1', 'GMNA_LC1', 'GMNIA_LC1_pA', 'GMNIA_LC1_mA', 'GMNIA_LC1_pB', 'GMNIA_LC1_pC',
          'MNA_LC2', 'GMNA_LC2', 'GMNIA_LC2_pA']:
    r = nl[j]
    lab = names[r['analysis']]
    if r['analysis'] == 'GMNIA':
        lab += ' %s%s' % ('+' if r['imperfection_sign'] == '1' else '-', r['FTQC'])
    val = float(r['LPF_last'] if r['analysis'] == 'MNA' else r['LPF_max'])
    rows.append((lab, r['load_case'], val, float(r['LPF_ref'])))
rows = [rows[0]] + rows[2:8] + [rows[1]] + rows[8:]          # LC1 block, then LC2 block

fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.50, right=0.95, top=0.80, bottom=0.12)
n = len(rows)
ys = list(range(n))[::-1]
ax.axvspan(-0.5, 0.5, color='#eef4fc', zorder=0)
ax.axvline(0, color=INK2, lw=1.2, zorder=1)
for yy, (lab, lc, v, ref) in zip(ys, rows):
    d = 100 * (v - ref) / ref
    ax.plot([0, d], [yy, yy], color=BLUE, lw=2.5, zorder=2)
    ax.plot(d, yy, 'o', color=BLUE, ms=11, mec='white', mew=2, zorder=3)
    txt = '0.00 %' if abs(d) < 0.005 else ('%+.2f %%' % d).replace('-', '\u2212')
    ax.text(d + (0.06 if d >= 0 else -0.06), yy, txt, ha='left' if d >= 0 else 'right',
            va='center', fontsize=13, color=INK)
ax.set_yticks(ys)
ax.set_yticklabels(['%s  (%s)\n%.4f vs %.3f' % (lab, lc, v, ref) for lab, lc, v, ref in rows], fontsize=13.5)
ax.set_xlim(-1.0, 1.0)
ax.set_ylim(-0.8, n - 0.3)
ax.set_xlabel('My result minus published result (%)', fontsize=15)
ax.text(0.04, -0.65, 'band: \u00b10.5 %', ha='left', va='bottom', fontsize=13, color=BLUE)
ax.axhline(n - 7.5, color=GRID, lw=1.5)
ax.spines['left'].set_visible(False)
ax.tick_params(axis='y', length=0)
fig.text(0.04, 0.955, '11 analyses. All within 0.35 %.', fontsize=26, fontweight='bold', color=INK)
fig.text(0.04, 0.915, '8-MW tower shell-buckling benchmark: my Abaqus results vs the published',
         fontsize=16, color=INK2)
fig.text(0.04, 0.89, 'reference solution (Sadowski & Seidel 2023), load factors',
         fontsize=16, color=INK2)
fig.text(0.04, 0.04, 'LC1: bending + compression.  LC2: the same plus twisting.  '
         '+A / -A: dent outward / inward.\nSame mesh as the paper: 266,513 shell elements (S4R). Abaqus 2024.',
         fontsize=13, color=INK2)
fig.savefig(os.path.join(out, 'chart_scorecard.png'))
plt.close(fig)
print('max |difference| %.3f %%' % max(abs(100 * (v - r) / r) for _, _, v, r in rows))
for r in rows:
    print('%-40s %s %.4f %.3f %+.3f%%' % (r[0], r[1], r[2], r[3], 100 * (r[2] - r[3]) / r[3]))
print('chart 1 points', list(zip(x, y, yp)))

# ---------------- Chart 3: load against top deflection (needs post_figures/curve_*.csv) ----------------
cdir = os.path.join(base, 'post_figures')
if os.path.exists(os.path.join(cdir, 'curve_GMNA_LC1.csv')):
    def curve(job):
        r = list(csv.DictReader(open(os.path.join(cdir, 'curve_%s.csv' % job))))
        return [float(q['U1_top_mm']) for q in r], [float(q['LPF']) for q in r]
    sets = [('GMNA_LC1', 'Perfect tower', '#6b6b6b'),
            ('GMNIA_LC1_pA', 'Class A dent (2.8 mm)', '#8fbdf0'),
            ('GMNIA_LC1_pB', 'Class B dent (4.6 mm)', '#3f8ee6'),
            ('GMNIA_LC1_pC', 'Class C dent (7.4 mm)', '#0b4fa6')]
    fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
    fig.subplots_adjust(left=0.12, right=0.95, top=0.80, bottom=0.14)
    ax.axhline(1.0, color=RED, lw=1.8, ls=(0, (6, 4)), zorder=1)
    ax.axhline(1.1, color=RED, lw=1.4, ls=(0, (1.5, 3)), zorder=1)
    ax.text(5, 0.985, 'design load', color=RED, va='top', fontsize=14)
    ax.text(5, 1.112, 'code check needs ≥ 1.1', color=RED, va='bottom', fontsize=14)
    for job, lab, col in sets:
        u, l = curve(job)
        k = l.index(max(l))
        ax.plot(u, l, color=col, lw=3, zorder=3, solid_capstyle='round')
        ax.plot(u[k], l[k], 'o', color=col, ms=11, mec='white', mew=2, zorder=4)
        ax.annotate('%s\npeak %.3f' % (lab, l[k]), (u[k], l[k]), xytext=(12, 0), textcoords='offset points',
                    fontsize=14, color=INK, va='center')
    ax.set_xlim(0, 470)
    ax.set_ylim(0, 1.3)
    ax.set_xlabel('Sideways deflection of the tower top (mm)', fontsize=16)
    ax.set_ylabel('Load factor  (x design load)', fontsize=16)
    ax.grid(axis='y', color=GRID, lw=1)
    ax.set_axisbelow(True)
    ax.text(300, 0.30, 'after the peak the wall folds\nand the load drops\n(class C curve, traced by the\narc-length method)',
            fontsize=13, color=INK2, va='top')
    fig.text(0.04, 0.955, 'Same tower, same load, four dents', fontsize=26, fontweight='bold', color=INK)
    fig.text(0.04, 0.915, 'Load against top deflection, nonlinear analysis (GMNA / GMNIA), load case LC1',
             fontsize=16, color=INK2)
    fig.text(0.04, 0.89, 'Each curve stops rising where the shell buckles: that peak is the strength.',
             fontsize=16, color=INK2)
    fig.text(0.04, 0.04, 'Abaqus 2024, 266,513 S4R shell elements, Riks arc-length method. '
             'Peaks agree with Sadowski & Seidel (2023)\nwithin 0.35 %. Dent shape = first buckling mode, '
             'size = EN 1993-1-6 quality classes A, B, C.', fontsize=12.5, color=INK2)
    fig.savefig(os.path.join(out, 'chart_load_deflection.png'))
    plt.close(fig)
    print('chart 3 done')
