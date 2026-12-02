"""Charts for Case 04 (crack in a 3-point bend specimen). Needs Python 3 with matplotlib.
Usage: python make_crack_charts.py <Case04 folder> <output folder>
Reads results_crack/comparison_bakker.csv, results_crack/contours.csv, results_crack_followup/followup_results.csv
and results_crack/SENB_aw050_h0050.inp (for the mesh picture)."""
import csv, math, os, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker
from matplotlib.collections import LineCollection
from matplotlib.patches import Polygon, FancyArrowPatch

base = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else '.'
os.makedirs(out, exist_ok=True)
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
BLUE, GREY, RED, ORANGE = '#257de0', '#9c9c9c', '#ec4647', '#e08a25'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 15, 'axes.edgecolor': '#b0b0b0',
                     'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.spines.top': False, 'axes.spines.right': False})
MINUS = '−'


def sgn(v, d=2):
    return (('%+.' + str(d) + 'f') % v).replace('-', MINUS)


cmp_rows = list(csv.DictReader(open(os.path.join(base, 'results_crack/comparison_bakker.csv'))))
aw = sorted([r for r in cmp_rows if r['study'] in ('aw',) or (r['study'] == 'mesh' and r['tip_element_mm'] == '0.05')],
            key=lambda r: float(r['a_over_W']))

# ---------------- Chart 1: difference to the two published solutions ----------------
x = [float(r['a_over_W']) for r in aw]
d_s = [float(r['FE_vs_Srawley_pct']) for r in aw]
d_b = [float(r['FE_vs_Bakker_pct']) for r in aw]
fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.13, right=0.95, top=0.83, bottom=0.15)
ax.axhspan(-0.5, 0.5, color='#eef4fc', zorder=0)
ax.axhline(0, color=INK2, lw=1.2, zorder=1)
ax.plot(x, d_s, '-o', color=GREY, lw=3, ms=11, mec='white', mew=2, zorder=3)
ax.plot(x, d_b, '-o', color=BLUE, lw=3, ms=11, mec='white', mew=2, zorder=4)
ax.annotate('vs ASTM E399 formula\n(Srawley 1976)', (x[0], d_s[0]), xytext=(18, -6), textcoords='offset points',
            fontsize=15, color=INK, va='top')
ax.annotate('%s %%' % sgn(d_s[0]), (x[0], d_s[0]), xytext=(-12, 0), textcoords='offset points',
            fontsize=15, color=INK, ha='right', va='center', fontweight='bold')
ax.annotate('vs Bakker (1995): within 0.07 %\nfor every crack length', (x[-1], d_b[-1]), xytext=(0, 22),
            textcoords='offset points', fontsize=15, color=INK, ha='right', va='bottom', fontweight='bold')
ax.text(0.07, 0.44, '\u00b10.5 % band = accuracy stated for the ASTM E399 formula', fontsize=13, color=BLUE, va='top')
ax.set_xlim(0.05, 0.75)
ax.set_ylim(-3.2, 0.9)
ax.set_xticks([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7])
ax.set_xlabel('Crack length  a / W', fontsize=16)
ax.set_ylabel('My K$_I$ minus published K$_I$  (%)', fontsize=16)
ax.grid(axis='y', color=GRID, lw=1)
ax.set_axisbelow(True)
fig.text(0.04, 0.955, 'My crack model disagreed with the ASTM formula.', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, 'A 1995 paper explained the gap.', fontsize=25, fontweight='bold', color=BLUE)
fig.text(0.04, 0.87, 'Stress intensity K$_I$ of a cracked 3-point bend specimen (ASTM E399), Abaqus,\n'
         'J-integral (10 contours), converged mesh', fontsize=15, color=INK2)
fig.text(0.04, 0.035, 'The ASTM formula ignores how the point load disturbs the bending stresses, so for short cracks it gives\n'
         'a higher K than the more exact solution (Bakker 1995, Int. J. Fracture 71). Mesh, beam length and supports\nwere tested: none of them changes my result.',
         fontsize=12.5, color=INK2)
fig.savefig(os.path.join(out, 'chart_crack_vs_handbooks.png'))
plt.close(fig)

# ---------------- Chart 2: what I tested (a/W = 0.1) ----------------
fu = {(r['variant'], r['a_over_W']): float(r['err_pct']) for r in csv.DictReader(open(os.path.join(base, 'results_crack_followup/followup_results.csv')))}
b01 = [r for r in aw if r['a_over_W'] == '0.10'][0]
tests = [('My model (base)', fu[('base', '0.10')], GREY),
         ('Largest elements 2 mm \u2192 1 mm', fu[('fine', '0.10')], GREY),
         ('Beam ends 4x further past supports', fu[('overhang', '0.10')], GREY),
         ('Load and supports on 2 mm pads', fu[('patch', '0.10')], GREY),
         ('Compare with Bakker (1995) instead', float(b01['FE_vs_Bakker_pct']), BLUE)]
fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.42, right=0.95, top=0.83, bottom=0.17)
ys = list(range(len(tests)))[::-1]
for yy, (lab, v, col) in zip(ys, tests):
    ax.barh(yy, v, height=0.55, color=col, zorder=3)
    if v < -0.5:
        ax.text(v + 0.1, yy, '%s %%' % sgn(v), va='center', ha='left', fontsize=16, color='white', fontweight='bold')
    else:
        ax.text(v - 0.08, yy, '%s %%' % sgn(v), va='center', ha='right', fontsize=16, color=INK, fontweight='bold')
ax.set_yticks(ys)
ax.set_yticklabels([t[0] for t in tests], fontsize=15)
ax.axvline(0, color=INK2, lw=1.2)
ax.set_xlim(-4.2, 0.6)
ax.set_xlabel('Difference in K$_I$, short crack a/W = 0.1  (%)\n(vs the ASTM E399 formula; last bar vs Bakker 1995)', fontsize=14)
ax.spines['left'].set_visible(False)
ax.tick_params(axis='y', length=0)
ax.grid(axis='x', color=GRID, lw=1)
ax.set_axisbelow(True)
fig.text(0.04, 0.955, 'Before blaming the formula,', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, 'I tried to break my own model', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.87, 'Short crack (a/W = 0.1): my K$_I$ was 2.7 % below the ASTM formula. Three tests,\nthen a better reference.', fontsize=15, color=INK2)
fig.text(0.04, 0.05, 'Finer mesh and longer beam: no change at all (to 3 decimals). Spreading the supports over a\n'
         'flat 2 mm pad makes it worse: the pad stops the beam from rotating like a roller would.\n'
         'Against Bakker (1995), who includes the effect of the point load: '+sgn(float(b01['FE_vs_Bakker_pct']))+' %.',
         fontsize=12.5, color=INK2)
fig.savefig(os.path.join(out, 'chart_crack_investigation.png'))
plt.close(fig)

# ---------------- Chart 3: mesh convergence and path independence ----------------
mesh = sorted([r for r in cmp_rows if r['study'] == 'mesh'], key=lambda r: -float(r['tip_element_mm']))
cont = [r for r in csv.DictReader(open(os.path.join(base, 'results_crack/contours.csv')))]
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.14, right=0.95, top=0.82, bottom=0.08, hspace=0.42)
hs = [float(r['tip_element_mm']) for r in mesh]
db = [float(r['FE_vs_Bakker_pct']) for r in mesh]
a1.axhline(0, color=INK2, lw=1.2)
a1.plot(hs, db, '-o', color=BLUE, lw=3, ms=11, mec='white', mew=2)
for h, v in zip(hs, db):
    a1.annotate('%s %%' % sgn(v, 3), (h, v), xytext=(0, -24), textcoords='offset points', ha='center', fontsize=13, color=INK)
a1.set_xscale('log')
a1.invert_xaxis()
a1.set_xticks(hs)
a1.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
a1.tick_params(axis='x', which='minor', length=0)
a1.set_xticklabels(['%g' % h for h in hs])
a1.set_ylim(-0.42, 0.08)
a1.set_xlabel('Size of the elements at the crack tip (mm)', fontsize=15)
a1.set_ylabel('K$_I$ vs Bakker (1995)  (%)', fontsize=15)
a1.set_title('Mesh study, a/W = 0.5: the result settles', fontsize=17, loc='left', color=INK)
a1.grid(axis='y', color=GRID, lw=1)
for job, col, lab in [('SENB_aw050_h0500', GREY, 'coarse mesh (0.5 mm)'), ('SENB_aw050_h0050', BLUE, 'fine mesh (0.05 mm)')]:
    rr = [r for r in cont if r['job'] == job]
    c = [int(r['contour']) for r in rr]
    k = [float(r['K_from_J']) for r in rr]
    a2.plot(c, [100 * (v / k[-1] - 1) for v in k], '-o', color=col, lw=3, ms=10, mec='white', mew=2, label=lab)
a2.axhline(0, color=INK2, lw=1.2)
a2.set_xticks(range(1, 11))
a2.set_xlabel('Contour (ring of elements around the crack tip)', fontsize=15)
a2.set_ylabel('K$_I$ vs the outermost ring  (%)', fontsize=15)
a2.set_title('J-integral: the same on every ring from ring 3 on', fontsize=17, loc='left', color=INK)
a2.legend(frameon=False, fontsize=14, loc='lower right')
a2.grid(axis='y', color=GRID, lw=1)
fig.text(0.04, 0.955, 'Two checks every crack model needs', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.915, 'Mesh convergence and path independence of the J-integral', fontsize=16, color=INK2)
fig.savefig(os.path.join(out, 'chart_crack_checks.png'))
plt.close(fig)

# ---------------- Picture: the model and the mesh at the crack tip ----------------
inp = os.path.join(base, 'results_crack/SENB_aw050_h0050.inp')
nodes, elems, sec = {}, [], None
for ln in open(inp):
    s = ln.strip()
    if s.startswith('*'):
        sec = 'n' if s.lower() == '*node' else ('e' if s.lower().startswith('*element') else None)
        continue
    p = [v.strip() for v in s.split(',')]
    if sec == 'n':
        nodes[int(p[0])] = (float(p[1]), float(p[2]))
    elif sec == 'e':
        elems.append([int(v) for v in p[1:5]])
segs = []
for e in elems:
    pts = [nodes[n] for n in e]
    segs.append(pts + [pts[0]])
fig, (b1, b2) = plt.subplots(2, 1, figsize=(10.8, 13.5), dpi=100, gridspec_kw={'height_ratios': [1, 1.6]})
fig.subplots_adjust(left=0.06, right=0.96, top=0.86, bottom=0.05, hspace=0.25)
for axx in (b1, b2):
    axx.add_collection(LineCollection(segs, colors=BLUE, linewidths=0.35))
    axx.set_aspect('equal')
    axx.axis('off')
W, a = 50.0, 25.0
b1.set_xlim(-8, 118)
b1.set_ylim(-14, 62)
b1.plot([0, 0], [0, a], color=RED, lw=4, solid_capstyle='butt')
b1.plot([0, 0], [a, W], color=INK, lw=1.5, ls=(0, (4, 3)))
b1.add_patch(Polygon([[100, 0], [96, -6], [104, -6]], closed=True, color=INK))
b1.add_patch(FancyArrowPatch((0, 60), (0, W + 0.5), arrowstyle='-|>', mutation_scale=22, color=INK, lw=2))
b1.text(2.5, 57, 'load P/2', fontsize=14, color=INK)
b1.text(101, -12.5, 'support', fontsize=14, color=INK, ha='center')
b1.text(-1.5, 10, 'crack', fontsize=14, color=RED, ha='right', rotation=90)
b1.text(-1.5, 38, 'symmetry', fontsize=14, color=INK, ha='right', rotation=90)
b1.set_title('Half model (the crack lies on the symmetry line), W = 50 mm, span S = 4W', fontsize=15, loc='left', color=INK)
b2.set_xlim(-0.6, 3.0)
b2.set_ylim(a - 1.6, a + 1.6)
b2.plot([0, 0], [a - 1.6, a], color=RED, lw=5, solid_capstyle='butt')
b2.plot(0, a, 'o', color=RED, ms=12)
b2.text(-0.08, a - 1.2, 'crack', fontsize=15, color=RED, ha='right', rotation=90)
b2.text(0.08, a + 0.05, 'crack tip', fontsize=15, color=RED, va='bottom')
b2.set_title('Crack tip close-up (3.2 mm tall): 0.05 mm elements at the tip',
             fontsize=15, loc='left', color=INK)
fig.text(0.04, 0.955, 'The model: a cracked bend specimen', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.915, 'Mesh written by my Python script (not meshed in CAE): 4,864 eight-node elements (CPE8)', fontsize=15, color=INK2)
fig.savefig(os.path.join(out, 'picture_crack_model_mesh.png'))
plt.close(fig)
print('charts done')
