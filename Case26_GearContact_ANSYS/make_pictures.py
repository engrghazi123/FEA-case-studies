# -*- coding: utf-8 -*-
"""Stress picture and video from the ANSYS tables:   python make_pictures.py <folder with csv> <folder with npz> picture|video|frame"""
import sys, os, math, csv, subprocess
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, matplotlib.tri as mtri
from matplotlib.colors import ListedColormap, BoundaryNorm
import gear_mesh as G, hand_formulas as H
from make_figures import INK, INK2, GRID, OR, BL, A as RA, B as RB, col, XL
F, MD, WHAT = (sys.argv[1:] + ['.', '.', 'picture'])[:3]
LEV = np.array([0,50,100,150,200,300,400,500,700,900]); CM = ListedColormap([plt.get_cmap('turbo')(v) for v in np.linspace(.06, .97, len(LEV) - 1)]); NORM = BoundaryNorm(LEV, CM.N)


class Job:
    def __init__(s, name):
        m = np.load('%s/%s_mesh.npz' % (MD, name)); s.n, s.X, s.E, s.n1, s.pos, s.ang = name, m['X'], m['E'][:, :3], int(m['n1']), m['pos'], m['ang']; s.c = {}
        ed = np.sort(np.concatenate([s.E[:, [0, 1]], s.E[:, [1, 2]], s.E[:, [2, 0]]]), axis=1); u, c = np.unique(ed, axis=0, return_counts=True); s.edge = u[c == 1]
    def stress(s, k):
        if k not in s.c:
            a = np.genfromtxt('%s/%s_%d.csv' % (F, s.n, k + 1), delimiter=',', skip_header=1, usecols=(0, 5)); v = np.zeros(len(s.X)); v[a[:, 0].astype(int) - 1] = a[:, 1]; s.c[k] = v
        return s.c[k]
    def at(s, g):
        """points in space and stress for a position; between two solved positions the stress is interpolated"""
        a = G.angles(g)[0]; P = np.concatenate([G.rot(s.X[:s.n1], a[0]), G.rot(s.X[s.n1:], a[1]) + [0, G.A]])
        i = min(max(int(np.searchsorted(s.pos, g) - 1), 0), len(s.pos) - 2); f = (g - s.pos[i]) / (s.pos[i + 1] - s.pos[i]); f = min(max(f, 0), 1)
        return P, (1 - f) * s.stress(i) + f * s.stress(i + 1) if 1e-6 < f < 1 - 1e-6 else s.stress(i + int(f > .5))


def draw(ax, J, g, box, clean=True):
    P, v = J.at(g); x0, x1, y0, y1 = box; T = P[J.E]; m = 3.; ok = (T[:, :, 0].max(1) > x0 - m) & (T[:, :, 0].min(1) < x1 + m) & (T[:, :, 1].max(1) > y0 - m) & (T[:, :, 1].min(1) < y1 + m)
    ax.tripcolor(mtri.Triangulation(P[:, 0], P[:, 1], J.E[ok]), v, cmap=CM, norm=NORM, shading='gouraud', rasterized=True)
    e = P[J.edge]; k = (e[:, :, 0].max(1) > x0) & (e[:, :, 0].min(1) < x1) & (e[:, :, 1].max(1) > y0) & (e[:, :, 1].min(1) < y1)
    from matplotlib.collections import LineCollection
    ax.add_collection(LineCollection(e[k], colors='#222222', linewidths=.9)); ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect('equal'); ax.axis('off')


def bar(fig, pos):
    cax = fig.add_axes(pos); cb = fig.colorbar(plt.cm.ScalarMappable(NORM, CM), cax=cax, orientation='horizontal', extend='max', ticks=LEV); cb.outline.set_visible(False); cb.ax.tick_params(length=0, labelsize=12)
    cax.set_xlabel('von Mises stress (MPa)', color=INK2, fontsize=12.5)


BOX = (-12.5, 14.5, G.RW1 - 15, G.RW1 + 15)
def movie_frame(fig_n, JA, JB, g):
    fig = plt.figure(figsize=(10.8, 10.8), dpi=100)
    fig.text(.04, .945, 'Gear teeth in contact:', fontsize=24, fontweight='bold', color=INK); fig.text(.04, .9, 'the load jumps from tooth to tooth.', fontsize=24, fontweight='bold', color=OR)
    fig.text(.04, .862, 'ANSYS, FZG type C test gears, 239 Nm. Very slow turning; the lower gear drives.', fontsize=13, color=INK2)
    for i, (J, n) in enumerate(((JA, 'No tip relief'), (JB, 'Tip relief 40 µm'))):
        ax = fig.add_axes([.04 + .47 * i, .4, .45, .42]); draw(ax, J, g, BOX); fig.text(.265 + .47 * i, .828, n, ha='center', fontsize=15, fontweight='bold', color=(OR, BL)[i])
    bar(fig, [.27, .365, .46, .014]); ax = fig.add_axes([.12, .07, .84, .215])
    s = np.linspace(-G.PB / 2, G.PB / 2, 300); x = col(RA, 'position_mm')
    for R, c in ((RA, OR), (RB, BL)):
        y = np.max([np.interp(s, x, col(R, 'pmax_pair_%s_MPa' % t)) for t in ('m1', '0', 'p1')], axis=0); ax.plot(s, y, color=c, lw=2.2); ax.plot(g, np.interp(g, s, y), 'o', color=c, ms=9)
        TOP = max(ax.get_ylim()[1], y.max() * 1.1)
    ax.axvline(g, color=INK, lw=1.2); ax.set_ylim(0, TOP); ax.set_xlim(s[0], s[-1]); ax.grid(color=GRID); ax.set_ylabel('Highest contact\npressure (MPa)', color=INK2); ax.set_xlabel('Turning by one tooth (mm along the line of action)', color=INK2)
    return fig


if __name__ == '__main__':
    os.makedirs('figures', exist_ok=True)
    if WHAT == 'test':
        J = Job('GC_D_stages'); J.pos = np.array([0., 1.]); fig, ax = plt.subplots(figsize=(9, 10)); J.c[0] = None; a = np.genfromtxt(F + '/GC_D_stages_6.csv', delimiter=',', skip_header=1, usecols=(0, 5)); v = np.zeros(len(J.X)); v[a[:, 0].astype(int) - 1] = a[:, 1]; J.c[0] = v; draw(ax, J, 0., BOX); fig.savefig('/tmp/gt.png'); sys.exit()
    JA, JB = Job('GC_A_norelief'), Job('GC_B_relief')
    if WHAT == 'picture':
        i = int(np.argmax(col(RA, 'pmax_pair_0_MPa'))); g = float(JA.pos[i]); u = np.array([math.cos(G.AW), math.sin(G.AW)]); c = np.array([0, G.RW1]) + g * u
        fig = plt.figure(figsize=(13.4, 9.4), dpi=100); fig.text(.03, .945, 'Where a tooth tip meets the other gear:', fontsize=22, fontweight='bold', color=INK); fig.text(.03, .9, 'tip relief removes the sharp load on the corner.', fontsize=22, fontweight='bold', color=OR)
        fig.text(.03, .86, 'ANSYS, same colour scale, 239 Nm on the pinion, position %.1f mm from the pitch point.' % g, fontsize=13, color=INK2)
        for k, (J, R, n) in enumerate(((JA, RA, 'No tip relief'), (JB, RB, 'Tip relief 40 µm'))):
            ax = fig.add_axes([.02 + .49 * k, .14, .47, .66]); draw(ax, J, g, (-13.5, 13.5, G.RW1 - 14, G.RW1 + 14)); fig.text(.255 + .49 * k, .815, ('%s: about %d MPa pressure at the tip' % (n, round(col(R, 'pmax_pair_0_MPa')[i], -1))) if col(R, 'pmax_pair_0_MPa')[i] > 0 else n + ': no contact at the tip', ha='center', fontsize=14.5, fontweight='bold', color=(OR, BL)[k])
        bar(fig, [.3, .08, .4, .016]); fig.savefig('figures/5_tip_contact_stress.png')
    elif WHAT == 'frame': movie_frame(0, JA, JB, float(sys.argv[4])).savefig('/tmp/gf.png')
    else:
        N, LOOP = 100, 3; os.makedirs('/tmp/gfr', exist_ok=True)
        for i in range(N): fig = movie_frame(i, JA, JB, -G.PB / 2 + G.PB * i / N); fig.savefig('/tmp/gfr/%03d.png' % i); plt.close(fig); print(i, flush=True)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-stream_loop', str(LOOP - 1), '-framerate', '20', '-i', '/tmp/gfr/%03d.png', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-movflags', '+faststart', 'figures/video_gear_contact.mp4'])
