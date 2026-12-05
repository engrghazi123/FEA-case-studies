# -*- coding: utf-8 -*-
"""Case 06, part L5 chart: shell model (no weld) vs solid model with the weld, FE / Efthymiou for joints J1, J2, J8.
Run: python make_tjoint_solid_chart.py [Case06 folder]
Needs results_tjoint/hotspot_scf.csv, results_tjoint_solid/tjs_summary.csv, results_tjoint_solid_weld1.5/tjs_summary.csv"""
import csv, os, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
BASE = sys.argv[1] if len(sys.argv) > 1 else '.'
FIG = os.path.join(BASE, 'figures'); os.makedirs(FIG, exist_ok=True)
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
BLUE, GREY, ORANGE = '#257de0', '#9c9c9c', '#e8710a'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 13, 'axes.edgecolor': '#b0b0b0',
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})
shell = dict((r['joint'], r) for r in csv.DictReader(open(os.path.join(BASE, 'results_tjoint', 'hotspot_scf.csv'))))
solid = dict((r['joint'], r) for r in csv.DictReader(open(os.path.join(BASE, 'results_tjoint_solid', 'tjs_summary.csv'))))
weld = dict((r['joint'], r) for r in csv.DictReader(open(os.path.join(BASE, 'results_tjoint_solid_weld1.5', 'tjs_summary.csv'))))
JOINTS = [('J1_b04_g12_t05', 'J1\nβ 0.4'), ('J2_b06_g12_t05', 'J2\nβ 0.6'), ('J8_b08_g20_t07', 'J8\nβ 0.8')]
LOCS = [('chord_saddle', 'Chord saddle'), ('chord_crown', 'Chord crown'), ('brace_saddle', 'Brace saddle'),
        ('brace_crown', 'Brace crown')]
out = open(os.path.join(BASE, 'results_tjoint_solid', 'shell_vs_solid.csv'), 'w')
out.write('joint,location,Efthymiou,shell_FE,shell_ratio,solid_FE,solid_ratio,solid_weld1.5_ratio\n')
fig, axs = plt.subplots(2, 2, figsize=(10.8, 13.5), dpi=100, sharey=True)
fig.subplots_adjust(left=0.10, right=0.97, top=0.72, bottom=0.15, hspace=0.38, wspace=0.12)
for ax, (loc, title) in zip(axs.flat, LOCS):
    ax.axhspan(0.8, 1.2, color='#f0f0f0', lw=0, zorder=0)
    ax.axhline(1.0, color=INK2, lw=1, zorder=1)
    for k, (j, lab) in enumerate(JOINTS):
        ef = float(solid[j][loc + '_Eft'])
        sh = float(shell[j][loc + '_A']) / float(shell[j][loc + '_Eft'])
        so = float(solid[j][loc + '_FE']) / ef
        wr = float(weld[j][loc + '_FE']) / ef if j in weld else None
        out.write('%s,%s,%.3f,%.3f,%.3f,%.3f,%.3f,%s\n' % (j, loc, ef, float(shell[j][loc + '_A']), sh,
                                                         float(solid[j][loc + '_FE']), so, '%.3f' % wr if wr else ''))
        ax.annotate('', xy=(k, so), xytext=(k, sh), arrowprops=dict(arrowstyle='->', color=GREY, lw=1.3,
                                                                   shrinkA=6, shrinkB=7), zorder=2)
        ax.plot(k, sh, 'o', ms=11, mfc='white', mec=GREY, mew=2, zorder=3)
        ax.plot(k, so, 'o', ms=11, color=BLUE, zorder=4)
        if wr:      # J2: orange diamond on the right, so the blue value goes below the point
            ax.text(k - 0.12, so - 0.1, '%.2f' % so, color=BLUE, fontsize=12.5, fontweight='bold', va='top', ha='center')
        else:
            ax.text(k + 0.16, so, '%.2f' % so, color=BLUE, fontsize=12.5, fontweight='bold', va='center')
        if wr:
            ax.plot(k + 0.28, wr, 'D', ms=9, color=ORANGE, zorder=4)
            ax.text(k + 0.42, wr, '%.2f' % wr, color=ORANGE, fontsize=12, fontweight='bold', va='center')
    ax.set_xticks(range(3)); ax.set_xticklabels([l for _, l in JOINTS])
    ax.set_xlim(-0.4, 2.75); ax.set_ylim(0, 3.2)
    ax.set_title(title, loc='left', fontsize=15, fontweight='bold', color=INK)
    ax.grid(axis='y', color=GRID); ax.set_axisbelow(True)
for ax in axs[:, 0]:
    ax.set_ylabel('FE / Efthymiou', fontsize=14)
fig.text(0.04, 0.955, 'Put the weld in the model,', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, 'and the brace-side error shrinks.', fontsize=25, fontweight='bold', color=BLUE)
fig.text(0.04, 0.85, 'Tubular T-joint, brace pulled (axial load): hot-spot SCF from Abaqus divided by the Efthymiou\n'
         'equations (DNV-RP-C203). Grey band: within ±20 %.', fontsize=14, color=INK2)
fig.legend([Line2D([], [], marker='o', ls='', ms=11, mfc='white', mec=GREY, mew=2),
            Line2D([], [], marker='o', ls='', ms=11, color=BLUE),
            Line2D([], [], marker='D', ls='', ms=9, color=ORANGE)],
           ['shell model, no weld', 'solid model with the weld (fillet radius = brace wall t)',
            'solid, J2 with a 1.5 x bigger weld'], loc='upper left', bbox_to_anchor=(0.04, 0.83), ncol=1,
           frameon=False, fontsize=13)
fig.text(0.04, 0.035, 'Solid: quadratic tetrahedra, quarter model, weld toe found on the surface; read-out points DNV-RP-C203 4.2.\n'
         'The fillet has one radius all round, so the weld at the saddle is small (4.5-13 mm leg); a bigger weld\n'
         'lowers the brace saddle. Chord crown: the stress there is mostly bending of the whole chord.',
         fontsize=11.5, color=INK2)
fig.savefig(os.path.join(FIG, 'chart_tjoint_shell_vs_solid.png'))
out.close()
print(open(os.path.join(BASE, 'results_tjoint_solid', 'shell_vs_solid.csv')).read())
