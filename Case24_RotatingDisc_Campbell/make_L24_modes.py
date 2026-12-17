"""L24 same-scale mode-shape pictures (Abaqus mesh M, 0 and 9000 rpm), from export_L24_modes.py output.
Usage: python make_L24_modes.py <results folder> <figure folder>"""
import sys, os, re, math
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
RES, OUT = sys.argv[1], sys.argv[2]
cls = pd.read_csv(os.path.join(RES, 'L24_freq_CAMP_M.csv'))
SEL = [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (0, 1)]          # (n, s)
fig, axs = plt.subplots(2, len(SEL), figsize=(3.0 * len(SEL), 6.9))
for row, rpm in enumerate((0, 9000)):
    d = pd.read_csv(os.path.join(RES, 'L24_modes_F%d.csv' % rpm))
    tri = mtri.Triangulation(d.x, d.y)
    xc = d.x.values[tri.triangles].mean(axis=1); yc = d.y.values[tri.triangles].mean(axis=1)
    tri.set_mask(np.hypot(xc, yc) < 50.5)
    c = cls[(cls.rpm == rpm) & (cls.out_of_plane_frac > 0.9)]
    for col, (n, s) in enumerate(SEL):
        q = c[(c.n_diam == n) & (c.s_circ == s)].sort_values('mode').iloc[0]
        name = [h for h in d.columns if re.match(r'm%d_' % int(q['mode']), h)][0]
        u = d[name].values; u = u / np.abs(u).max()
        ax = axs[row, col]
        tc = ax.tripcolor(tri, u, shading='gouraud', cmap='RdBu_r', vmin=-1, vmax=1)
        ax.tricontour(tri, u, levels=[0.0], colors='k', linewidths=0.9)
        ax.add_patch(plt.Circle((0, 0), 50, color='#555555'))
        ax.set_aspect('equal'); ax.axis('off')
        ax.set_title('n = %d, s = %d\n%.1f Hz' % (n, s, q.f_rot_Hz), fontsize=10)
    axs[row, 0].text(-330, 0, '%d rpm' % rpm, rotation=90, va='center', ha='center', fontsize=12, fontweight='bold')
cb = fig.colorbar(tc, ax=axs, orientation='horizontal', fraction=0.04, pad=0.03, aspect=50)
cb.set_label('out-of-plane displacement U3 / largest |U3| of the mode (same scale for all pictures; black line = node line)')
fig.suptitle('L24 – mode shapes of the hub-clamped disc (Abaqus, mesh M; grey = clamped hub, frequencies in the rotating disc)', fontsize=12)
fig.subplots_adjust(left=0.04, right=0.99, top=0.88, bottom=0.17, wspace=0.05, hspace=0.25)
fig.savefig(os.path.join(OUT, 'chart_L24_modes.png'), dpi=150)
