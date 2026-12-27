# -*- coding: utf-8 -*-
"""
Case 22 (S21) - video of the thermal shock: temperature and hoop stress in the pipe wall from 0.1 s to 200 s.

Colours and lines come from the exact solution (exact_thermal_shock.py, solved at every video frame);
the dots are the Abaqus results of run SHOCK_N120_DT (results_shock_DT/SHOCK_N120_DT_fields.csv).
Needs numpy, scipy, matplotlib and ffmpeg.
Run: python post/make_S21_video.py            -> figures/video_thermal_shock.mp4
     python post/make_S21_video.py 1 5 9 15   -> still pictures at these video seconds (still_*.png)
"""
import contextlib
import csv
import io
import os
import subprocess
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize, TwoSlopeNorm

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE)
sys.path.insert(0, CASE)
import exact_thermal_shock as ex

W, H, FPS = 1080, 1350, 30
INK, INK2, BLUE, ORANGE, GRID = '#16202c', '#5b6673', '#1f6fd6', '#d9480f', '#e4e8ec'
START, SWEEP, HOLD = 1.5, 13.0, 3.0              # s of video: before the shock, 0.1 -> 200 s, end picture
T_FIRST, T_LAST = 0.1, 200.0
A, B = ex.A_IN, ex.B_OUT
plt.rcParams.update({'font.family': 'DejaVu Sans', 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.edgecolor': '#a9b2bc', 'xtick.color': INK2, 'ytick.color': INK2})
CM_T = matplotlib.colormaps['inferno'].resampled(256)
CM_T = LinearSegmentedColormap.from_list('t', CM_T(np.linspace(0.12, 0.93, 256)))
CM_S = matplotlib.colormaps['RdBu_r']
NORM_T, NORM_S = Normalize(20, 300), TwoSlopeNorm(0, -300, 1000)


def exact(times):
    """r (mm), temperature and hoop stress, one row per time."""
    ex.TIMES = list(times)
    with contextlib.redirect_stdout(io.StringIO()):
        rows, _ = ex.solve()
    a = np.array(rows).reshape(len(times), -1, 6)
    return a[0, :, 1], a[:, :, 2], a[:, :, 5]


def abaqus_inside():
    out = {}
    with open(os.path.join(CASE, 'results_shock_DT', 'SHOCK_N120_DT_fields.csv')) as f:
        for q in csv.DictReader(f):
            if abs(float(q['r_mm']) - A) < 1e-6 and float(q['time_s']) <= T_LAST:
                out[float(q['time_s'])] = float(q['S_hoop_MPa'])
    return np.array(sorted(out.items()))


def time_at(v):
    """Pipe time at video second v (log scale, so the fast start can be seen); None before the shock."""
    if v < START:
        return None
    return T_FIRST * (T_LAST / T_FIRST) ** min((v - START) / SWEEP, 1.0)


class Film:
    def __init__(self, seconds):
        self.times = [time_at(v) for v in seconds]
        t = sorted({x for x in self.times if x is not None} | {T_FIRST})
        self.row = {x: i for i, x in enumerate(t)}
        self.t = np.array(t)
        self.r, self.T, self.S = exact(t)
        self.curve_t = np.geomspace(T_FIRST, T_LAST, 300)
        self.curve = exact(self.curve_t)[2][:, 0]
        self.ab = abaqus_inside()
        fig = self.fig = plt.figure(figsize=(W / 100, H / 100), dpi=100, facecolor='white')
        fig.text(.05, .957, 'A hot pipe meets cold water:', fontsize=31, weight='bold', color=INK)
        fig.text(.05, .921, 'where is the stress?', fontsize=31, weight='bold', color=BLUE)
        fig.text(.05, .893, 'Steel pipe, inside radius 150 mm, wall 40 mm, at 300 °C. The inside drops to 20 °C at once.',
                 fontsize=15.2, color=INK2)
        # half ring: left quarter temperature, right quarter hoop stress
        ax = fig.add_axes([.05, .515, .90, .36]); ax.axis('off')
        self.px = 1.0 * 2 * B / 1944
        x = (np.arange(1944) + .5) * self.px - B
        y = B - (np.arange(972) + .5) * self.px
        X, Y = np.meshgrid(x, y)
        self.rr = np.hypot(X, Y)
        self.wall = (self.rr >= A) & (self.rr <= B)
        self.left = X < 0
        self.img = np.zeros((*X.shape, 4), np.uint8)
        self.im = ax.imshow(self.img, extent=(-B, B, 0, B), interpolation='antialiased')
        ax.set_xlim(-B, B); ax.set_ylim(0, B * .36 * H / (.90 * W) * 2); ax.set_aspect('equal', anchor='S')
        th = np.linspace(0, np.pi, 300)
        for q in (A, B):
            ax.plot(q * np.cos(th), q * np.sin(th), color=INK, lw=1.2, clip_on=False)
        ax.plot([0, 0], [A, B], color='white', lw=5); ax.plot([-B, -A], [0, 0], color=INK, lw=1.2); ax.plot([A, B], [0, 0], color=INK, lw=1.2)
        self.clock = ax.text(0, 88, '', fontsize=50, weight='bold', color=INK, ha='center', va='center')
        self.clock2 = ax.text(0, 117, '', fontsize=16, color=INK2, ha='center', va='center')
        self.water = ax.text(0, 56, '', fontsize=16, color=BLUE, ha='center', va='center')
        ax.text(-136, 6, 'Temperature', fontsize=18, weight='bold', color=INK, ha='left')
        ax.text(136, 6, 'Hoop stress', fontsize=18, weight='bold', color=INK, ha='right')
        for x0, cm, n, tk, unit in ((.05, CM_T, NORM_T, (20, 100, 200, 300), '°C'), (.57, CM_S, NORM_S, (-300, 0, 500, 1000), 'MPa')):
            c = fig.add_axes([x0, .482, .32, .014])
            v = np.linspace(n.vmin, n.vmax, 400)
            c.imshow(cm(n(v))[None], aspect='auto', extent=(n.vmin, n.vmax, 0, 1))
            c.set_yticks([]); c.set_xticks(tk); c.tick_params(length=0, labelsize=14); [s.set_visible(False) for s in c.spines.values()]
            fig.text(x0 + .33, .484, unit, fontsize=14, color=INK2)
        self.say = fig.text(.05, .412, '', fontsize=18.5, weight='bold', color=INK, linespacing=1.3)
        # charts
        a1 = fig.add_axes([.10, .115, .36, .235]); a2 = fig.add_axes([.59, .115, .36, .235])
        for a in (a1, a2):
            a.grid(color=GRID, lw=1); a.set_axisbelow(True); a.tick_params(labelsize=13.5, length=0)
            a.set_ylim(-320, 1050); a.set_yticks((-250, 0, 250, 500, 750, 1000)); a.axhline(0, color='#a9b2bc', lw=1.2)
        a1.set_xlim(0, 40); a1.set_xlabel('distance from the inside surface (mm)', fontsize=14, color=INK2)
        a1.set_title('Hoop stress through the wall (MPa)', loc='left', fontsize=14.5, color=INK2, pad=9)
        a2.set_xscale('log'); a2.set_xlim(T_FIRST * .85, T_LAST * 1.15); a2.set_xticks((.1, 1, 10, 100), ('0.1', '1', '10', '100')); a2.minorticks_off()
        a2.set_xlabel('time after the shock (s)', fontsize=14, color=INK2)
        a2.set_title('Hoop stress at the inside (MPa)', loc='left', fontsize=14.5, color=INK2, pad=9)
        self.prof, = a1.plot([], [], color=BLUE, lw=3.2)
        self.l2, = a2.plot([], [], color=BLUE, lw=3.2)
        self.pts, = a2.plot([], [], 'o', ms=9, mfc='white', mec=ORANGE, mew=2.4, zorder=5)
        a2.plot([.13, .25], [-90, -90], color=BLUE, lw=3.2); a2.text(.32, -90, 'exact solution', fontsize=13.5, color=INK2, va='center')
        a2.plot([.18], [-200], 'o', ms=9, mfc='white', mec=ORANGE, mew=2.4); a2.text(.32, -200, 'Abaqus', fontsize=13.5, color=INK2, va='center')
        self.val = a1.text(39, 930, '', fontsize=15.5, weight='bold', color=INK, ha='right', va='center')
        self.val2 = a1.text(39, 800, '', fontsize=15.5, weight='bold', color=INK, ha='right', va='center')
        fig.text(.05, .022, 'Colours and lines: exact solution (Carslaw and Jaeger, Timoshenko). Dots: Abaqus, 120 elements through the wall.\n'
                 'Elastic steel: real steel would yield at these stresses. Real water cools the surface more slowly.',
                 fontsize=12.2, color=INK2, linespacing=1.45)

    def draw(self, k):
        t = self.times[k]
        if t is None:
            T, S = np.full_like(self.r, 300.), np.zeros_like(self.r)
        else:
            i = self.row[t]; T, S = self.T[i], self.S[i]
        ri = np.linspace(A, B, 1601)
        ct = (CM_T(NORM_T(np.interp(ri, self.r, T))) * 255).astype(np.uint8)
        cs = (CM_S(NORM_S(np.interp(ri, self.r, S))) * 255).astype(np.uint8)
        j = np.rint((self.rr - A) / (B - A) * 1600).clip(0, 1600).astype(int)
        for side, c in ((self.wall & self.left, ct), (self.wall & ~self.left, cs)):
            self.img[side] = c[j[side]]
        self.im.set_data(self.img)
        self.prof.set_data(self.r - A, S)
        if t is None:
            self.clock.set_text('300 °C'); self.clock2.set_text('before the shock'); self.water.set_text('')
            self.say.set_text('The whole pipe is hot. Nothing holds it, so there is no stress.')
            self.l2.set_data([], []); self.pts.set_data([], []); self.val.set_text(''); self.val2.set_text('')
            return
        self.clock.set_text('%.1f s' % t if t < 9.95 else '%.0f s' % t); self.clock2.set_text('after the shock')
        self.water.set_text('cold water inside, 20 °C')
        m = self.curve_t <= t
        self.l2.set_data(np.append(self.curve_t[m], t), np.append(self.curve[m], S[0]))
        p = self.ab[self.ab[:, 0] <= t * 1.0001]; self.pts.set_data(p[:, 0], p[:, 1])
        self.val.set_text('inside %.0f' % S[0]); self.val2.set_text(('outside %.0f' % S[-1]).replace('-', '\u2212'))
        if t < 3:
            s = 'Only a thin layer at the inside is cold. It wants to shrink,\nbut the hot wall behind it holds it: high tension.'
        elif t < 60:
            s = 'The cold moves into the wall. The tension at the inside falls,\nand the outer part of the wall is in compression.'
        elif t < T_LAST * .999:
            s = 'The whole wall gets cold and shrinks together.\nThe stress fades away.'
        else:
            s = 'The highest stress comes in the first moment.\nAbaqus stays within 0.7 % of the exact solution.'
        self.say.set_text(s)

    def frame(self, k):
        self.draw(k); self.fig.canvas.draw()
        return np.asarray(self.fig.canvas.buffer_rgba())[:, :, :3]


def main():
    if len(sys.argv) > 1:
        sec = [float(x) for x in sys.argv[1:]]
        f = Film(sec)
        for k, v in enumerate(sec):
            f.frame(k); f.fig.savefig('still_%04.1f.png' % v, dpi=100)
        return
    n = int(round((START + SWEEP + HOLD) * FPS))
    f = Film([k / FPS for k in range(n)])
    out = os.path.join(CASE, 'figures', 'video_thermal_shock.mp4')
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS),
                          '-i', '-', '-c:v', 'libx264', '-crf', '20', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out],
                         stdin=subprocess.PIPE)
    last = None
    for k in range(n):
        if last is None or f.times[k] != f.times[k - 1]:        # still parts are drawn once
            last = f.frame(k).tobytes()
        p.stdin.write(last)
    p.stdin.close()
    if p.wait():
        sys.exit('ffmpeg failed')
    print(out, '%.1f s' % (n / FPS))


if __name__ == '__main__':
    main()
