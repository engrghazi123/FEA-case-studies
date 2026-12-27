# -*- coding: utf-8 -*-
"""
Case 19 (S20) - sketch of the three foundation models, and a video of the first sway mode with two of them.

Mode shapes: results_soil/mode1_shape_SOIL_NREL.csv and mode1_shape_SOIL_PY38.csv (read from the Abaqus results).
Frequencies: README section 3 (0.1789 Hz and 0.1607 Hz). Both towers start together and sway at their own frequency.
A frequency analysis gives the shape and the speed of the sway, not its size: the size in the video is chosen.
Needs numpy, matplotlib and ffmpeg.
Run: python post/make_S20_sway.py            -> figures/chart_S20_model_sketch.png and figures/video_sway_two_soils.mp4
     python post/make_S20_sway.py 1 5 9      -> still pictures at these video seconds (still_*.png)
"""
import csv
import os
import subprocess
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1350, 30
INK, INK2, BLUE, ORANGE, GRID = '#16202c', '#5b6673', '#1f6fd6', '#d9480f', '#e4e8ec'
STEEL, SEA, SOIL = '#8f9aa6', '#cfe3f5', '#e9dcc3'
TIP, BED, TP, TOP = -75.0, -30.0, 15.0, 144.386     # m: pile tip, seabed, transition piece, tower top
F = {'SOIL_NREL': 0.1789, 'SOIL_PY38': 0.1607}      # Hz
SPEED, MOVE, HOLD = 3.0, 15.0, 3.0                  # x real time; s of video: swaying, end picture
SWAY = 13.0                                         # m, drawn sway of the tower top (chosen)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.edgecolor': '#a9b2bc', 'xtick.color': INK2, 'ytick.color': INK2})


def shape(job):
    """z (m) and movement of mode 1, tower top = 1."""
    with open(os.path.join(CASE, 'results_soil', 'mode1_shape_%s.csv' % job)) as f:
        a = np.array([[float(q[c]) for c in ('z_m', 'u_x', 'u_y')] for q in csv.DictReader(f)])
    a = a[np.argsort(a[:, 0])]
    u = a[:, 1] if np.abs(a[:, 1]).max() > np.abs(a[:, 2]).max() else a[:, 2]
    return a[:, 0], u / u[-1]


def radius(z):
    pts = []
    for name in ('iea15mw_monopile_geometry.csv', 'iea15mw_tower_geometry.csv'):
        with open(os.path.join(CASE, 'data', name)) as f:
            for q in csv.reader(f):
                try:
                    pts.append((float(q[0]), float(q[1]) / 2))
                except ValueError:
                    pass
    p = np.array(sorted(pts))
    return np.interp(z, p[:, 0], p[:, 1])


def spring(x0, x1, z, n=4, h=1.5):
    """Zigzag line from x0 to x1 at height z."""
    s = np.linspace(0, 1, 2 * n + 1); y = np.zeros(2 * n + 1); y[1::2] = h * (-1.0) ** np.arange(n)
    x = x0 + (x1 - x0) * (0.12 + 0.76 * s)
    return np.r_[x0, x, x1], z + np.r_[0, y, 0]


def ground(ax, half):
    ax.axhspan(BED, 0, color=SEA, lw=0); ax.axhspan(-88, BED, color=SOIL, lw=0)
    ax.plot([-half, half], [0, 0], color='#7fb0dc', lw=1.5); ax.plot([-half, half], [BED, BED], color='#b59f72', lw=1.5)
    ax.set_xlim(-half, half); ax.set_ylim(-88, 158); ax.set_aspect('equal'); ax.axis('off')


ZS = np.arange(-70.0, -30.0, 5.0)


class Tower:
    """One structure with its foundation; move(u) shifts it sideways by u(z) in m."""
    def __init__(self, ax, kind, u_of_z, z0):
        self.kind, self.u_of_z = kind, u_of_z
        self.z = np.linspace(z0, TOP, 260); self.R = radius(self.z)
        self.body = plt.Polygon(np.zeros((4, 2)), closed=True, fc=STEEL, ec=INK, lw=1.3, zorder=3); ax.add_patch(self.body)
        self.mass, = ax.plot([0], [TOP + 3], 'o', ms=23, mfc=INK, mec='white', mew=1.5, zorder=4)
        self.sp = []
        if kind == 'pile':
            self.sp = [(z, s, ax.plot([], [], color=ORANGE, lw=1.7, zorder=2)[0]) for z in ZS for s in (-1, 1)]
            for s in (-1, 1):
                ax.plot([s * 21] * 2, [-73, -32], color=INK2, lw=2)
        if kind == 'seabed':
            for s in (-1, 1):
                ax.plot(*spring(s * 5, s * 21, BED + 3), color=BLUE, lw=2.2, zorder=5); ax.plot([s * 21] * 2, [BED, BED + 6], color=INK2, lw=2.5)
            t = np.radians(np.linspace(200, 340, 40)); ax.plot(9 * np.cos(t), BED + 1 + 9 * np.sin(t), color=BLUE, lw=2.4)
            ax.annotate('', (9.3, BED + 1.2), (8.1, BED - 3.6), arrowprops=dict(arrowstyle='-|>', color=BLUE, lw=2.2))
            ax.annotate('', (-9.3, BED + 1.2), (-8.1, BED - 3.6), arrowprops=dict(arrowstyle='-|>', color=BLUE, lw=2.2))
        if kind == 'clamp':
            ax.plot([-14, 14], [BED, BED], color=INK, lw=4, zorder=5)
            for x in np.arange(-13, 14, 4.0):
                ax.plot([x, x - 3.5], [BED, BED - 5], color=INK, lw=1.6)
        self.move(0.0)

    def move(self, a):
        u = a * self.u_of_z(self.z)
        self.body.set_xy(np.c_[np.r_[u - self.R, (u + self.R)[::-1]], np.r_[self.z, self.z[::-1]]])
        self.mass.set_data([u[-1]], [TOP + 3])
        for z, s, l in self.sp:
            l.set_data(*spring(a * float(self.u_of_z(z)) + s * 5, s * 21, z))


def sketch():
    fig = plt.figure(figsize=(15, 11), dpi=110, facecolor='white')
    fig.text(.03, .945, 'The model: one tower and monopile, three foundations', fontsize=24, weight='bold', color=INK)
    fig.text(.03, .912, 'IEA 15 MW reference wind turbine, Abaqus shell model. Drawn to scale (springs and top mass: symbols).', fontsize=14, color=INK2)
    zero = lambda z: 0 * np.asarray(z, float)
    for k, (kind, name, line, f, c) in enumerate((
            ('clamp', 'Clamped at the seabed', 'nothing moves at the seabed', '0.179 Hz', INK),
            ('seabed', 'Springs at the seabed', 'sideways, rocking, vertical, twisting\n(values of the NREL report)', '0.179 Hz', BLUE),
            ('pile', 'Pile in the soil', 'p-y springs down to the pile tip\n(sand, friction angle 35° to 40°)', '0.158 to 0.162 Hz', ORANGE))):
        ax = fig.add_axes([.03 + .325 * k, .13, .30, .765]); ground(ax, 50)
        Tower(ax, kind, zero, TIP if kind == 'pile' else BED)
        ax.plot([-6.5, 6.5], [TP, TP], color=INK, lw=3, zorder=5)
        fig.text(.18 + .325 * k, .098, name, fontsize=17, weight='bold', color=c, ha='center')
        fig.text(.18 + .325 * k, .087, line, fontsize=12.5, color=INK2, ha='center', va='top')
        fig.text(.18 + .325 * k, .016, 'first frequency ' + f, fontsize=14.5, weight='bold', color=INK, ha='center')
        if k == 0:
            kw = dict(fontsize=12.5, color=INK, va='center')
            ax.text(10, TOP + 3, 'rotor and nacelle\nas one mass, 1017 t', **kw)
            ax.text(10, 80, 'tower, 129 m\nØ 10 m to 6.5 m', **kw)
            ax.text(10, TP + 3, 'transition piece\n100 t', **kw)
            ax.text(10, -14, 'monopile Ø 10 m\nwater 30 m deep', fontsize=11.5, color=INK, va='center')
            ax.text(-49, 4, 'sea surface', fontsize=11.5, color=INK2); ax.text(-49, BED + 3, 'seabed', fontsize=11.5, color=INK2)
        if k == 2:
            ax.text(24, -52, '45 m in\nthe soil', fontsize=12.5, color=INK, va='center')
    fig.savefig(os.path.join(CASE, 'figures', 'chart_S20_model_sketch.png')); plt.close(fig)


class Film:
    def __init__(self):
        fig = self.fig = plt.figure(figsize=(W / 100, H / 100), dpi=100, facecolor='white')
        fig.text(.05, .957, 'Same wind turbine, two soil models:', fontsize=29, weight='bold', color=INK)
        fig.text(.05, .921, 'which one sways slower?', fontsize=29, weight='bold', color=BLUE)
        fig.text(.05, .893, 'IEA 15 MW turbine on a monopile, first sway mode from Abaqus. 3 x faster than real time.', fontsize=15.5, color=INK2)
        self.sh = {j: shape(j) for j in F}
        self.tw, self.count = [], []
        for x0, job, kind, c, name in ((.05, 'SOIL_NREL', 'seabed', BLUE, 'Springs at the seabed'), (.52, 'SOIL_PY38', 'pile', ORANGE, 'Pile in the soil')):
            z, u = self.sh[job]
            ax = fig.add_axes([x0, .375, .43, .46]); ground(ax, 88)
            self.tw.append(Tower(ax, kind, lambda q, z=z, u=u: np.interp(q, z, u), z[0]))
            fig.text(x0, .858, name, fontsize=19, weight='bold', color=c)
            fig.text(x0, .838, '%.3f Hz: one sway takes %.1f s' % (F[job], 1 / F[job]), fontsize=14.5, color=INK2)
            self.count.append((ax.text(-84, 118, '', fontsize=34, weight='bold', color=c), F[job]))
            ax.text(-84, 104, 'sways', fontsize=14.5, color=INK2)
            if kind == 'pile':
                ax.text(27, -55, 'sand holds\nthe pile', fontsize=13.5, color=INK2, va='center')
            else:
                ax.text(27, -55, 'soil only as\nsprings here', fontsize=13.5, color=INK2, va='center')
                ax.annotate('', (18, BED - 2), (30, -45), arrowprops=dict(arrowstyle='-|>', color=INK2, lw=1.4))
            ax.text(-84, 3, 'sea', fontsize=12.5, color=INK2); ax.text(-84, BED - 9, 'seabed', fontsize=12.5, color=INK2)
        # close-up of the lower part, and movement of the tower top
        a1 = fig.add_axes([.10, .105, .34, .205]); a2 = fig.add_axes([.56, .105, .39, .205])
        for a in (a1, a2):
            a.grid(color=GRID, lw=1); a.set_axisbelow(True); a.tick_params(labelsize=13, length=0)
        a1.axhspan(-75, BED, color=SOIL, lw=0, alpha=.7); a1.axhspan(BED, 0, color=SEA, lw=0, alpha=.7)
        a1.set_ylim(-75, 0); a1.set_yticks((-75, -30, 0), ('pile tip', 'seabed', 'sea')); a1.set_xlim(-7, 7); a1.set_xticks((-6, -3, 0, 3, 6))
        a1.set_xlabel('sideways movement (% of tower top)', fontsize=13.5, color=INK2)
        a1.set_title('Close-up below the sea surface', loc='left', fontsize=14.5, color=INK2, pad=8)
        a2.set_xlim(0, MOVE * SPEED); a2.set_ylim(-1.15, 1.15); a2.set_yticks((-1, 0, 1), ('left', '0', 'right'))
        a2.set_xlabel('real time (s)', fontsize=13.5, color=INK2); a2.set_title('Movement of the tower top', loc='left', fontsize=14.5, color=INK2, pad=8)
        self.near, self.hist = [], []
        for job, c in zip(F, (BLUE, ORANGE)):
            z, u = self.sh[job]; m = z <= 0.5
            a1.plot(100 * u[m], z[m], color=c, lw=1, alpha=.45); a1.plot(-100 * u[m], z[m], color=c, lw=1, alpha=.45)
            self.near.append((a1.plot([], [], color=c, lw=4)[0], 100 * u[m], z[m]))
            self.hist.append(a2.plot([], [], color=c, lw=3)[0])
        self.say = fig.text(.05, .347, '', fontsize=17, weight='bold', color=INK)
        fig.text(.05, .020, 'Tower and monopile: Abaqus shell model, rotor and nacelle as one mass. Seabed springs: NREL report. Pile: DNV p-y\n'
                 'springs, sand 38°. The size of the sway is chosen, and it is drawn much larger than in reality. No water mass, no wind.',
                 fontsize=11.8, color=INK2, linespacing=1.45)

    def frame(self, v):
        t = min(v, MOVE) * SPEED
        T = np.linspace(0, t, max(2, int(t * 12)))
        for tw, (txt, f), (l, u, z), h in zip(self.tw, self.count, self.near, self.hist):
            s = np.sin(2 * np.pi * f * t)
            tw.move(SWAY * s); l.set_data(s * u, z); h.set_data(T, np.sin(2 * np.pi * f * T)); txt.set_text('%.1f' % (f * t))
        self.say.set_text('Both start together.' if v < 3 else 'The pile bends and moves in the soil. The seabed springs hardly move.' if v < 9
                          else 'The tower with the pile falls behind.' if v < MOVE else 'With the pile in the soil the tower sways 10 % slower.')
        self.fig.canvas.draw()
        return np.asarray(self.fig.canvas.buffer_rgba())[:, :, :3]


def main():
    film = Film()
    if len(sys.argv) > 1:
        for v in map(float, sys.argv[1:]):
            film.frame(v); film.fig.savefig('still_%04.1f.png' % v, dpi=100)
        return
    sketch()
    out = os.path.join(CASE, 'figures', 'video_sway_two_soils.mp4')
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-crf', '20', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out],
                         stdin=subprocess.PIPE)
    for k in range(int(MOVE * FPS) + 1):
        pic = film.frame(k / FPS).tobytes(); p.stdin.write(pic)
    for k in range(int(HOLD * FPS) - 1):
        p.stdin.write(pic)
    p.stdin.close()
    if p.wait():
        sys.exit('ffmpeg failed')
    print(out)


if __name__ == '__main__':
    main()
