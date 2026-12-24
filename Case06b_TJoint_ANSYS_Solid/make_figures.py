# -*- coding: utf-8 -*-
"""Charts of Case 06b. Run: python make_figures.py   (needs make_tjoint_mesh.py, results_three_joints.csv and the
ANSYS pictures in figures/)"""
import csv, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.lines import Line2D
from make_tjoint_mesh import build
INK, INK2, GRID, BLUE, GREY, ORANGE = '#191919', '#666666', '#e6e6e6', '#257de0', '#9c9c9c', '#e8710a'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 13, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2,
                     'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})
R = list(csv.DictReader(open('results_three_joints.csv')))
def val(j, solver, wall, loc, weld='concave t'):
    b = [r for r in R if r['joint'] == j][0]['beta']
    e = [r for r in R if r['joint'] == 'Efthymiou' and r['beta'] == b][0]
    f = [r for r in R if r['joint'] == j and r['solver'] == solver and r['chord_wall'] == wall and r['weld'] == weld][0]
    return float(f[loc]) / float(e[loc])
# ---------------- chart 1: FE / Efthymiou, wall open against wall intact
fig, axs = plt.subplots(2, 2, figsize=(10.8, 13.5), dpi=100, sharey=True)
fig.subplots_adjust(left=.1, right=.97, top=.73, bottom=.13, hspace=.34, wspace=.1)
for ax, (loc, title) in zip(axs.flat, [('brace_saddle', 'Brace saddle'), ('chord_crown', 'Chord crown'),
                                       ('chord_saddle', 'Chord saddle'), ('brace_crown', 'Brace crown')]):
    ax.axhspan(.8, 1.2, color='#f0f0f0', lw=0, zorder=0); ax.axhline(1, color=INK2, lw=1, zorder=1)
    for k, (j, s) in enumerate([('J1', 'CalculiX'), ('J2', 'ANSYS'), ('J8', 'CalculiX')]):
        o, i = val(j, 'Abaqus (Case 06)', 'open', loc), val(j, s, 'intact', loc)
        if abs(o - i) > .12:
            ax.annotate('', xy=(k, i), xytext=(k, o), arrowprops=dict(arrowstyle='->', color=GREY, lw=1.4, shrinkA=7, shrinkB=8))
        ax.plot(k, o, 'o', ms=12, mfc='white', mec=GREY, mew=2.2, zorder=3); ax.plot(k, i, 'o', ms=12, color=BLUE, zorder=4)
        d = 0 if abs(o - i) > .12 else .06 * (1 if o > i else -1)
        ax.text(k + .14, o + d, '%.2f' % o, color=INK2, va='center', fontsize=13)
        ax.text(k + .14, i - d, '%.2f' % i, color=BLUE, va='center', fontsize=13, fontweight='bold')
    ax.set_xticks(range(3)); ax.set_xticklabels(['β 0.4', 'β 0.6', 'β 0.8']); ax.set_xlim(-.4, 2.65); ax.set_ylim(0, 2.4)
    ax.set_title(title, loc='left', fontsize=16, fontweight='bold', color=INK); ax.grid(axis='y', color=GRID); ax.set_axisbelow(True)
for ax in axs[:, 0]: ax.set_ylabel('FE / Efthymiou', fontsize=14)
fig.text(.04, .952, 'My model had a hole in the chord.', fontsize=26, fontweight='bold', color=INK)
fig.text(.04, .912, 'Closing it fixed most of the brace-saddle error.', fontsize=25, fontweight='bold', color=BLUE)
fig.text(.04, .845, 'Welded tubular T-joints, brace pulled: hot-spot SCF from solid models divided by the\n'
         'Efthymiou equations (DNV-RP-C203). Grey band: within ±20 %.', fontsize=14.5, color=INK2)
fig.legend([Line2D([], [], marker='o', ls='', ms=12, mfc='white', mec=GREY, mew=2.2), Line2D([], [], marker='o', ls='', ms=12, color=BLUE)],
           ['chord wall cut open under the brace (my first model, Abaqus)', 'chord wall intact, same weld (ANSYS for β 0.6, CalculiX for β 0.4 and 0.8)'],
           loc='upper left', bbox_to_anchor=(.03, .83), frameon=False, fontsize=14)
fig.text(.04, .035, 'Concave weld, radius = brace wall thickness. β = brace / chord diameter.\n'
         'The brace crown now comes out below the equation (0.60-0.72).', fontsize=13, color=INK2)
fig.savefig('figures/chart_wall_open_vs_intact.png'); plt.close(fig)
# ---------------- chart 2: section through the saddle + ANSYS contours
fig = plt.figure(figsize=(10.8, 13.5), dpi=100)
faces = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
COL = [('open', 'Chord wall cut open', INK, 'figures/ansys_wall_open_concave_weld.png'),
       ('intact', 'Chord wall intact', BLUE, 'figures/ansys_wall_intact_concave_weld.png')]
for c, (wall, title, col, png) in enumerate(COL):
    x0 = .04 + .48 * c
    xyz, el, _, _ = build(.6, 12, .5, wall, 'fillet', 1.0)
    P = []
    for f in faces:
        q = xyz[el[:, f] - 1]; m = (abs(q[..., 2]) < 1e-3).all(1); P.append(q[m][..., :2])
    P = np.concatenate(P)
    ax = fig.add_axes([x0, .53, .44, .25])
    for s in (1, -1):
        ax.add_collection(PolyCollection(P * [s, 1], facecolor='#cfe0f5' if wall == 'intact' else '#e4e4e4', edgecolor='#7d8894', lw=.35))
    ax.set_xlim(-480, 480); ax.set_ylim(150, 730); ax.set_aspect('equal'); ax.axis('off')
    ax.annotate('hole' if wall == 'open' else 'wall continues', xy=(0, 445 if wall == 'open' else 480), xytext=(0, 600), ha='center',
                fontsize=14, color=col, fontweight='bold', arrowprops=dict(arrowstyle='->', color=col, lw=1.6))
    fig.text(x0 + .22, .795, title, ha='center', fontsize=18, fontweight='bold', color=col)
    im = plt.imread(png)[270:1225, 125:1310]
    a2 = fig.add_axes([x0, .185, .44, .31]); a2.imshow(im); a2.axis('off')
    fig.text(x0 + .22, .175, 'Hot-spot SCF, brace saddle: %.1f' % (10.051 if wall == 'open' else 6.770), ha='center', fontsize=15, fontweight='bold', color=col)
fig.text(.04, .952, 'Same joint, same weld.', fontsize=26, fontweight='bold', color=INK)
fig.text(.04, .912, 'Only the wall under the brace changed.', fontsize=25, fontweight='bold', color=BLUE)
fig.text(.04, .848, 'Welded tubular T-joint (chord 1000 x 41.7 mm, brace 600 x 20.8 mm), brace pulled with 100 MPa.\n'
         'Efthymiou equation at the brace saddle: 6.2', fontsize=14, color=INK2)
fig.text(.04, .505, 'Section through the saddle (mesh)', fontsize=13, color=INK2)
cols = ['#0000ff', '#00a0ff', '#00ffff', '#00ffa0', '#00ff00', '#b2ff00', '#ffff00', '#ff0000', '#bdbdbd']
for k, q in enumerate(cols):
    fig.add_artist(plt.Rectangle((.14 + .08 * k, .108), .08, .02, color=q, lw=0, transform=fig.transFigure))
    if k < 8: fig.text(.14 + .08 * k, .088, '%d' % (100 * k), ha='center', fontsize=12.5, color=INK2)
fig.text(.14 + .08 * 8.5, .088, '> 800', ha='center', fontsize=12.5, color=INK2)
fig.text(.04, .135, 'Largest principal stress, MPa (cut-out of the quarter model)', fontsize=13, color=INK2)
fig.text(.04, .035, 'Solved with Ansys Student 2027 R1 as self-learning work.', fontsize=12.5, color=INK2)
fig.savefig('figures/chart_section_and_stress.png')
