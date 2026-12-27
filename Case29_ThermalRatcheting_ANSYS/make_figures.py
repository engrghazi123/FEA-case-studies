# -*- coding: utf-8 -*-
"""Charts and video of the ratcheting runs:   python make_figures.py <folder with BR_A_map tables> charts|frame|video"""
import sys, os, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge
from post_bree import read
INK, INK2, GRID, OR, BL, GR = '#191919', '#666666', '#e6e6e6', '#d9620a', '#257de0', '#2a9d5c'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 13, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})
F, WHAT = (sys.argv[1:] + ['.', 'charts'])[:2]
P, H = read(F, 'BR_A_map'); X, Y = P[:, 1], P[:, 2]; NC = len(H)-1; G = (H[-1]-H[-6])/5*1e6; RATCH = G > 5.
B = np.loadtxt('own_boundary.csv', delimiter=',', skiprows=1)
SHOW = [(.6, 1.5, GR), (.6, 2.5, BL), (.6, 4., OR)]
idx = lambda x, y: int(np.argmin(abs(X-x)+abs(Y-y)))


def title(fig, a, b, sub, y=.945): fig.text(.04, y, a, fontsize=24, fontweight='bold', color=INK); fig.text(.04, y-.045, b, fontsize=24, fontweight='bold', color=OR); fig.text(.04, y-.078, sub, fontsize=13, color=INK2, va='top')


def frame(c):
    """c = number of cycles (may be between two)"""
    fig = plt.figure(figsize=(10.8, 10.8), dpi=100); title(fig, 'Hot and cold, again and again:', 'a pressurised tube can keep on growing.', 'ANSYS. Same pressure in all three tubes, only the temperature difference is different.\nGrowth drawn 10 times larger.')
    i0 = min(int(c), NC-1); f = c-i0; h = (1-f)*H[i0]+f*H[i0+1]
    for k, (x, y, col) in enumerate(SHOW):
        ax = fig.add_axes([.03+.32*k, .47, .3, .3]); ax.set_xlim(-2, 2); ax.set_ylim(-2, 2); ax.set_aspect('equal'); ax.axis('off'); r = 1+10*h[idx(x, y)]*1; ax.add_patch(Wedge((0, 0), r+.06, 0, 360, width=.12, color=col)); ax.add_patch(plt.Circle((0, 0), 1., fill=False, ls='--', color=INK2, lw=1.2)); ax.text(0, 0, '+%.2f %%' % (100*h[idx(x, y)]), ha='center', va='center', fontsize=17, fontweight='bold', color=INK)
        fig.text(.18+.32*k, .78, 'thermal stress = %.1f × yield' % y, ha='center', fontsize=13, fontweight='bold', color=col)
    ax = fig.add_axes([.12, .08, .83, .33]); n = np.arange(NC+1)
    for x, y, col in SHOW: v = H[:, idx(x, y)]*100; ax.plot(n, v, color=col, lw=1, alpha=.35); m = np.r_[n[n <= c], c]; ax.plot(m, np.interp(m, n, v), color=col, lw=3); ax.plot(c, np.interp(c, n, v), 'o', color=col, ms=9)
    ax.set_xlim(0, NC); ax.set_ylim(0); ax.grid(color=GRID); ax.set_xlabel('Number of temperature cycles'); ax.set_ylabel('Growth of the diameter (%)'); return fig


if __name__ == '__main__':
    os.makedirs('figures', exist_ok=True)
    if WHAT == 'charts':
        fig, ax = plt.subplots(figsize=(10.8, 10.8), dpi=100); fig.subplots_adjust(left=.11, right=.95, top=.78, bottom=.09); title(fig, 'When does a hot pressure tube', 'grow with every temperature cycle?', '%d tubes in one ANSYS model: constant pressure, repeated temperature difference\nthrough the wall, steel without hardening, %d cycles.' % (len(X), NC))
        yy = np.linspace(0, 6.6, 300); cl = np.where(yy >= 2, 1/np.maximum(yy, .1), 1-yy/4); ax.plot(cl, yy, '--', color=INK2, lw=2, label='Classic Bree limit (hoop stress only)'); bx = np.linspace(B[0, 0], B[-1, 0], 200); ax.plot(bx, np.interp(bx, B[:, 0], B[:, 0]*B[:, 1])/bx, color=INK, lw=2.4, label='Closed tube, separate Python program')
        ax.scatter(X[~RATCH], Y[~RATCH], s=95, color=BL, zorder=3, label='ANSYS: stops growing'); ax.scatter(X[RATCH], Y[RATCH], s=95, color=OR, zorder=3, label='ANSYS: grows with every cycle')
        ax.set_xlim(0, 1.2); ax.set_ylim(0, 6.6); ax.grid(color=GRID); ax.set_axisbelow(True); ax.set_xlabel('Pressure: hoop stress / yield stress'); ax.set_ylabel('Temperature difference: thermal stress / yield stress'); ax.legend(loc='upper right', framealpha=.95, edgecolor='none'); fig.savefig('figures/1_growth_map.png')
        fig, ax = plt.subplots(figsize=(10.8, 10.8), dpi=100); fig.subplots_adjust(left=.12, right=.95, top=.78, bottom=.09); title(fig, 'Same pressure, larger temperature swing:', 'from a small first step to endless growth.', 'Growth of the tube diameter, ANSYS (lines) and a separate Python program (dots).\nPressure: hoop stress = 0.6 × yield stress.'); own = np.load('own_grid_tube.npy')[1:, :, 0]
        for x, y, c in [(.6, 1.5, GR), (.6, 2.0, '#8a63c9'), (.6, 2.5, BL), (.6, 3., '#c2a200'), (.6, 4., OR)]: i = idx(x, y); ax.plot(range(NC+1), H[:, i]*100, color=c, lw=2.6, label='thermal stress = %.1f × yield' % y); ax.plot(range(0, NC+1, 3), own[0:NC+1:3, i]*100, 'o', color=c, ms=7, mec=INK, mew=.6)
        ax.set_xlim(0, NC+.3); ax.set_ylim(0); ax.grid(color=GRID); ax.legend(frameon=False); ax.set_xlabel('Number of temperature cycles'); ax.set_ylabel('Growth of the diameter (%)'); fig.savefig('figures/2_growth_cycles.png')
    elif WHAT == 'frame': frame(float(sys.argv[3])).savefig('/tmp/bf.png')
    else:
        import subprocess; N = 150; os.makedirs('/tmp/bfr', exist_ok=True)
        for i in range(N): fig = frame(NC*i/(N-1)); fig.savefig('/tmp/bfr/%03d.png' % i); plt.close(fig)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '15', '-i', '/tmp/bfr/%03d.png', '-vf', 'tpad=stop_mode=clone:stop_duration=2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-movflags', '+faststart', 'figures/video_ratcheting.mp4'])
