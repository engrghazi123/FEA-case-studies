"""Case 14 - charts from results_crack3d/front_results.csv:
  figures/chart_sc_tension.png   K along the crack front, tension: Abaqus (dots) vs Newman-Raju (lines), 3 crack shapes x 3 depths
  figures/chart_sc_bending.png   the same for bending
  figures/chart_sc_mesh.png      mesh check: coarse / normal / fine mesh for two crack shapes
K is shown as the geometry factor F = K / (sigma sqrt(pi a / Q)), Q = 1 + 1.464 (a/c)^1.65 (Newman-Raju).
Run from the case folder (normal Python 3 with matplotlib):  python make_L14_charts.py
"""
import csv
import math
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.environ.get('SC_RESULTS', os.path.join(HERE, 'results_crack3d', 'front_results.csv'))
FIG = os.environ.get('SC_FIG', os.path.join(HERE, 'figures'))
T, SIG = 20.0, 100.0
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
COL = {0.2: '#9fc5f2', 0.5: '#257de0', 0.8: '#0b3d91'}
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 14, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2})

rows = list(csv.DictReader(open(SRC)))


def series(ac, at, mesh, load):
    pts = [r for r in rows if float(r['a_over_c']) == ac and float(r['a_over_t']) == at and r['mesh'] == mesh]
    a = at * T
    norm = SIG * math.sqrt(math.pi * a / (1.0 + 1.464 * ac ** 1.65))
    ph = [float(r['phi_deg']) for r in pts]
    fe = [float(r['K1_' + load]) / norm for r in pts]
    nr = [float(r['K_NR_' + load]) / norm for r in pts]
    return ph, fe, nr


def chart(load, title, title2, fname):
    fig = plt.figure(figsize=(14, 6.6), dpi=100)
    for i, ac in enumerate((0.2, 0.5, 1.0)):
        ax = fig.add_axes([0.06 + 0.315 * i, 0.19, 0.27, 0.56])
        for at in (0.2, 0.5, 0.8):
            ph, fe, nr = series(ac, at, 'f', load)
            ax.plot(ph, nr, '-', color=COL[at], lw=2.2)
            ax.plot(ph[::2], fe[::2], 'o', color=COL[at], ms=5, mec='white', mew=0.8)
        ax.set_title('a/c = %g' % ac, fontsize=15, color=INK)
        ax.set_xlim(0, 90)
        ax.set_xticks([0, 30, 60, 90])
        ax.set_xlabel('front angle phi (deg)', color=INK)
        if i == 0:
            ax.set_ylabel('F = K / (sigma sqrt(pi a / Q))', color=INK)
        ax.grid(color=GRID)
        ax.set_axisbelow(True)
        if load == 'bending':
            ax.axhline(0, color='#b0b0b0', lw=1)
    h = [plt.Line2D([], [], color=COL[at], lw=2.2, marker='o', mec='white') for at in (0.2, 0.5, 0.8)]
    h += [plt.Line2D([], [], color=INK2, lw=2.2), plt.Line2D([], [], color=INK2, lw=0, marker='o')]
    fig.legend(h, ['a/t = 0.2', 'a/t = 0.5', 'a/t = 0.8', 'line: Newman-Raju (1981)', 'dots: Abaqus (fine mesh)'],
               loc='lower center', ncol=5, frameon=False, fontsize=12)
    fig.text(0.06, 0.95, title, fontsize=22, weight='bold', color=INK, va='top')
    fig.text(0.06, 0.885, title2, fontsize=13, color=INK2, va='top')
    out = os.path.join(FIG, fname)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print('written', out)


def mesh_chart():
    fig = plt.figure(figsize=(14, 6.6), dpi=100)
    for i, (ac, at) in enumerate(((0.5, 0.5), (0.2, 0.8))):
        ax = fig.add_axes([0.06 + 0.48 * i, 0.13, 0.42, 0.62])
        for mesh, col, lab in (('c', '#c4c4c4', 'coarse, 3 696 elements'), ('m', '#7fb2ee', 'normal, 9 072'),
                               ('f', '#0b3d91', 'fine, 23 712')):
            ph, fe, nr = series(ac, at, mesh, 'tension')
            ax.plot(ph, fe, 'o-', color=col, ms=3.5, lw=1.4, label=lab)
        ax.plot(ph, nr, '-', color='#ec4647', lw=2.2, label='Newman-Raju (1981)')
        ax.set_title('a/c = %g, a/t = %g, tension' % (ac, at), fontsize=15, color=INK)
        ax.set_xlim(0, 90)
        ax.set_xticks([0, 30, 60, 90])
        ax.set_xlabel('front angle phi (deg)', color=INK)
        if i == 0:
            ax.set_ylabel('F = K / (sigma sqrt(pi a / Q))', color=INK)
        ax.grid(color=GRID)
        ax.set_axisbelow(True)
        ax.legend(frameon=False, fontsize=11, loc='best')
    fig.text(0.06, 0.95, 'Mesh check: the long, deep crack needs the fine mesh', fontsize=22, weight='bold', color=INK, va='top')
    fig.text(0.06, 0.885, 'The middle shape changes little with the mesh; for a/c = 0.2, a/t = 0.8 the coarse and normal meshes '
             'give a saw-tooth near the surface.', fontsize=13, color=INK2, va='top')
    out = os.path.join(FIG, 'chart_sc_mesh.png')
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print('written', out)


if __name__ == '__main__':
    os.makedirs(FIG, exist_ok=True)
    chart('tension', 'Surface crack under tension: Abaqus matches Newman-Raju',
          'Plate t = 20 mm, half-elliptical surface crack, depth a, half-length c. Geometry factor F along the crack front\n(phi = 0: plate surface, 90 deg: deepest point).',
          'chart_sc_tension.png')
    chart('bending', 'Under bending, deep cracks differ more from Newman-Raju',
          'Same cracks, bending stress (+ at the cracked surface). Abaqus is higher in the middle of the front for the long crack\n'
          '(a/c = 0.2, a/t = 0.5-0.8: up to 16 % of the peak K) and for a/c = 0.5, a/t = 0.8.', 'chart_sc_bending.png')
    mesh_chart()
