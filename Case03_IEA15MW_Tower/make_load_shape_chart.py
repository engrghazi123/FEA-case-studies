"""IEA 15 MW: same base moment, two load shapes - moment along the height and the resulting strength.
Python 3 + matplotlib. Usage: python make_load_shape_chart.py <tower_geometry.csv> <out folder>"""
import sys, os, math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
geo, out = sys.argv[1], sys.argv[2]
INK, INK2, GRID = '#191919', '#5f5f5f', '#e6e6e6'
BLUE, GREY, RED, ORANGE = '#257de0', '#8c8c8c', '#ec4647', '#e08a25'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.spines.top': False, 'axes.spines.right': False})
rows = [l.strip().split(',') for l in open(geo) if l.strip() and not l.startswith('#') and not l.lower().startswith('z')]
zs = np.array([float(r[0]) for r in rows]); ds = np.array([float(r[1]) for r in rows])
ztop, zbot = zs[-1], zs[0]
F, MTOP, MBASE = 2.8, 52.7, 415.0             # MN, MNm
z = np.linspace(zbot, ztop, 2000)
r = np.interp(z, zs, ds) / 2.0
dz = z[1] - z[0]
# spread wind: force per height proportional to the diameter, scaled so the base moment is 415 MNm
w = r / np.sum(r * (z - zbot) * dz) * (MBASE - F * (ztop - zbot))   # MN/m
M_point = MTOP + F * (ztop - z)
M_dist = np.array([F * (ztop - zi) + np.sum(w[z > zi] * (z[z > zi] - zi) * dz) for zi in z])
print('base moments', M_point[0], M_dist[0], 'at z=120:', np.interp(120, z, M_point), np.interp(120, z, M_dist),
      'at z=106:', np.interp(106, z, M_point), np.interp(106, z, M_dist), 'total wind MN', np.sum(w * dz))

fig = plt.figure(figsize=(10.8, 13.5), dpi=100)
fig.text(0.05, 0.955, 'Same tower, same base moment,', fontsize=27, fontweight='bold', color=INK)
fig.text(0.05, 0.915, 'different answer', fontsize=27, fontweight='bold', color=BLUE)
fig.text(0.05, 0.865, 'IEA 15 MW tower, Abaqus GMNIA. Both load cases give 415 MNm at the tower base;\n'
         'only the way the load is spread over the height differs.', fontsize=14.5, color=INK2)
a = fig.add_axes([0.10, 0.17, 0.36, 0.62])
a.plot(M_point, z, color=GREY, lw=3)
a.plot(M_dist, z, color=BLUE, lw=3)
a.plot([np.interp(120.0, z, M_point)], [120.0], 'o', color=GREY, ms=13, mec='white', mew=2.5)
a.plot([np.interp(106.1, z, M_dist)], [106.1], 'o', color=BLUE, ms=13, mec='white', mew=2.5)
a.annotate('buckles at\nz = 120 m', (np.interp(120.0, z, M_point), 120), xytext=(14, 4), textcoords='offset points',
           fontsize=12, color=INK2, va='bottom')
a.annotate('buckles at\nz = 106 m', (np.interp(106.1, z, M_dist), 106.1), xytext=(66, 0), textcoords='offset points', arrowprops=dict(arrowstyle='-', color=BLUE, lw=1),
           fontsize=12, color=BLUE, ha='left', va='top')
a.set_xlim(0, 440)
a.set_ylim(10, 150)
a.set_xlabel('Bending moment (MNm)', fontsize=14)
a.set_ylabel('Height above sea level (m)', fontsize=14)
a.grid(color=GRID)
a.set_axisbelow(True)
a.set_title('Moment along the tower', fontsize=16, loc='left', color=INK, pad=12)
a.text(288, 147, 'Grey: thrust +\ntop moment\n(52.7 MNm)', fontsize=11.5, color=INK2, va='top', linespacing=1.4)
a.text(288, 122, 'Blue: thrust +\nwind along the\nheight (0.9 MN)', fontsize=11.5, color=BLUE, va='top', linespacing=1.4)

b = fig.add_axes([0.58, 0.17, 0.38, 0.62])
labels = ['Perfect\ntower', 'Dent\nclass A']
vp = [1.4861, 1.3420]; vd = [1.9377, 1.6473]
x = np.arange(2)
b.bar(x - 0.19, vp, 0.36, color=GREY, zorder=3)
b.bar(x + 0.19, vd, 0.36, color=BLUE, zorder=3)
for xi, v in zip(x - 0.19, vp):
    b.text(xi, (1.53 if abs(v - 1.485) < 0.06 else v + 0.03), '%.2f' % v, ha='center', fontsize=14, color=INK2, fontweight='bold')
for xi, v in zip(x + 0.19, vd):
    b.text(xi, v + 0.03, '%.2f' % v, ha='center', fontsize=14, color=BLUE, fontweight='bold')
b.axhline(1.485, color=RED, lw=1.6, ls=(0, (6, 4)), zorder=4)
b.text(1.95, 1.43, 'needed\n1.485', ha='right', va='top', fontsize=12.5, color=RED)
b.set_xlim(-0.55, 1.98)
b.text(0.81, 1.22, 'fails', ha='center', fontsize=12, color='white', fontweight='bold', zorder=5)
b.text(1.19, 1.76, 'passes', ha='center', fontsize=12, color=BLUE, fontweight='bold')
b.set_xticks(x)
b.set_xticklabels(labels, fontsize=13)
b.set_ylim(0, 2.2)
b.set_ylabel('Peak load factor', fontsize=14)
b.grid(axis='y', color=GRID)
b.set_axisbelow(True)
b.set_title('Strength', fontsize=16, loc='left', color=INK, pad=12)
fig.text(0.05, 0.03, 'Simplified load cases built from published maxima (NREL/TP-5000-75698); not a full design load set and\n'
         'not a verdict on the IEA design. Dent: buckling-mode shape scaled to EN 1993-1-6 class A for each load case.',
         fontsize=11.5, color=INK2, linespacing=1.5)
fig.savefig(os.path.join(out, 'chart_iea_load_shape.png'))
