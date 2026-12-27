# -*- coding: utf-8 -*-
"""Charts, stress picture and video of the three crack growth runs:   python make_figures.py <folder with the ANSYS tables> charts|picture|video|frame"""
import sys, os, json, glob, subprocess
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.tri as mtri
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Circle
from post_crack import front, face, HOLES, JOBS, HT
INK, INK2, GRID, OR, BL, GR = '#191919', '#666666', '#e6e6e6', '#d9620a', '#257de0', '#2a9d5c'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 13, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})
F, WHAT = (sys.argv[1:] + ['res', 'charts'])[:2]
NAME = dict(CG_A='Plate 1: crack 22.4 mm\nbelow the top edge', CG_C='Plate 3: crack 23.2 mm\nbelow the top edge', CG_B='Plate 2: crack 25.6 mm\nbelow the top edge'); ORDER = ['CG_A', 'CG_C', 'CG_B']; COL = dict(CG_A=OR, CG_B=BL, CG_C=GR)
R = {j: front(F, j) for j in ORDER if os.path.exists('%s/%s_front.csv' % (F, j))}
OWN = {j: json.load(open('own_%.1f.json' % JOBS[j])) for j in ORDER}
P_B = 3600/4.                                                     # N per mm thickness
LEV = np.array([0, 50, 100, 150, 200, 250, 300, 400, 600]); CM = ListedColormap([plt.get_cmap('turbo')(v) for v in np.linspace(.06, .97, len(LEV)-1)]); NORM = BoundaryNorm(LEV, CM.N)


def title(fig, a, b, sub, y=.945, dy=.045, fs=24): fig.text(.04, y, a, fontsize=fs, fontweight='bold', color=INK); fig.text(.04, y-dy, b, fontsize=fs, fontweight='bold', color=OR); fig.text(.04, y-dy-.03, sub, fontsize=13, color=INK2, va='top')
def plate(ax, H):
    ax.plot([0, 50, 50, 0, 0, 1.7, 1.7, 0, 0], [0, 0, 48, 48, H+2.5, H+1.5, H-1.5, H-2.5, 0], color=INK, lw=1.5); [ax.add_patch(Circle((x, y), r, fc='white', ec=INK, lw=1.5)) for x, y, r in HOLES]; ax.set_xlim(-1.5, 51.5); ax.set_ylim(49.5, -1.5); ax.set_aspect('equal'); ax.axis('off')


def stress(ax, j, k, scale=4):
    x, y, ux, uy, s, s1, T = face(F, j, k); X, Y = x+scale*ux, HT-y-scale*uy; ax.tricontourf(mtri.Triangulation(X, Y, T), np.clip(s, 0, 899), levels=[*LEV, 900], colors=[*[CM(i) for i in range(CM.N)], CM(CM.N-1)])
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1); u, c = np.unique(e, axis=0, return_counts=True); from matplotlib.collections import LineCollection
    ax.add_collection(LineCollection(np.stack([X, Y], 1)[u[c == 1]], colors='#222222', linewidths=.9)); ax.set_xlim(-4, 54); ax.set_ylim(54, -6); ax.set_aspect('equal'); ax.axis('off')


def bar(fig, pos):
    cb = fig.colorbar(plt.cm.ScalarMappable(NORM, CM), cax=fig.add_axes(pos), orientation='horizontal', extend='max', ticks=LEV); cb.outline.set_visible(False); cb.ax.tick_params(length=0, labelsize=12); cb.ax.set_xlabel('von Mises stress (MPa)', color=INK2, fontsize=12.5)


def frame(ks):
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100); title(fig, 'Same plate, same load:', 'the height of the first crack decides where it goes.', 'ANSYS, fatigue crack growth, elastic material. Movement drawn 4 times larger.', .93, .05, 28)
    for i, j in enumerate(ORDER):
        ax = fig.add_axes([.02+.325*i, .13, .31, .6]); k = min(ks[j], len(R[j])); stress(ax, j, R[j][k-1]['step']); fig.text(.175+.325*i, .74, NAME[j].replace('\n', ' '), ha='center', fontsize=14.5, fontweight='bold', color=COL[j]); fig.text(.175+.325*i, .105, '%s load cycles' % format(int(round(R[j][k-1]['N'], -3)), ','), ha='center', fontsize=14, color=INK)
    bar(fig, [.35, .06, .3, .016]); return fig


if __name__ == '__main__':
    os.makedirs('figures', exist_ok=True)
    if WHAT == 'charts':
        fig = plt.figure(figsize=(16, 8.4), dpi=100); title(fig, 'A shift of 3 mm sends the crack', 'to a different hole.', 'Fatigue crack paths in three plates that differ only in the height of the first crack. ANSYS (3D) and a separate 2D Python program.\nTests by D. Wagner: plate 1 ended at the upper large hole, plate 2 at the lower large hole, plate 3 at the small hole.', .925, .058)
        for i, j in enumerate(ORDER):
            ax = fig.add_axes([.02+.325*i, .03, .31, .64]); plate(ax, JOBS[j]); o = [p for p in OWN[j] if 'x' in p]; ax.plot([1.7]+[p['x'] for p in o], [JOBS[j]]+[p['y'] for p in o], color='#9a9a9a', lw=5, label='2D Python program'); r = R[j]; ax.plot([1.7]+[p['x'] for p in r], [JOBS[j]]+[p['y'] for p in r], color=COL[j], lw=2.4, label='ANSYS'); ax.plot(18, JOBS[j], '|', color=INK, ms=14, mew=2)
            fig.text(.175+.325*i, .675, NAME[j].replace('\n', ' '), ha='center', fontsize=14, fontweight='bold', color=COL[j]); ax.legend(frameon=False, loc='upper left', bbox_to_anchor=(.38, .99), fontsize=11.5)
        fig.savefig('figures/1_crack_paths.png')
        fig, ax = plt.subplots(figsize=(10.8, 10.8), dpi=100); fig.subplots_adjust(left=.12, right=.95, top=.76, bottom=.1); title(fig, 'Stress intensity at the crack tip:', 'ANSYS and a 2D Python program agree.', 'Opening mode KI at mid thickness along the crack, load 3.6 kN, thickness 4 mm (assumed).\nThe 2D values are turned from plane stress to plane strain, as ANSYS uses inside a solid.')
        for j in ORDER:
            r = R[j]; s = np.r_[0, np.cumsum(np.hypot(np.diff([p['x'] for p in r]), np.diff([p['y'] for p in r])))]; ax.plot(s, [p['K1']/31.623 for p in r], 'o-', ms=5, color=COL[j], lw=2, label=NAME[j].split(':')[0]+', ANSYS'); o = [p for p in OWN[j] if 'x' in p]; ax.plot([p['a'] for p in o], [p['K1']*P_B/31.623/.91**.5 for p in o], '--', color=COL[j], lw=1.8, label=NAME[j].split(':')[0]+', Python')
        ax.set_xlabel('Crack growth from the first crack (mm)'); ax.set_ylabel('Stress intensity KI (MPa √m)'); ax.grid(color=GRID); ax.legend(frameon=False); ax.set_xlim(-.5, 27.5); ax.set_ylim(0, 270); fig.savefig('figures/2_stress_intensity.png')
    elif WHAT == 'picture': frame({j: 10**6 for j in ORDER}).savefig('figures/3_stress_last_step.png')
    elif WHAT == 'frame': frame({j: int(sys.argv[3]) for j in ORDER}).savefig('/tmp/cf.png')
    else:
        os.makedirs('/tmp/cfr', exist_ok=True); n = max(map(len, R.values())); w = int(sys.argv[3]); nw = int(sys.argv[4])
        for i in range(1, n+1):
            if i % nw == w: fig = frame({j: i for j in ORDER}); fig.savefig('/tmp/cfr/%03d.png' % i); plt.close(fig)
