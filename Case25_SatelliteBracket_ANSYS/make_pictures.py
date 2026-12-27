# -*- coding: utf-8 -*-
"""Stress picture, mode shapes and video from the ANSYS modes.
    python make_pictures.py FOLDER     (FOLDER holds SB_A_start_ansys.npz and SB_B_light_ansys.npz, written by post_modes.py)
Colours: 3-sigma von Mises stress from the 24 ANSYS modes. The zones next to the washers and unit pads are grey, because the model is glued there."""
import sys, os, subprocess
import numpy as np, pyvista as pv
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
pv.OFF_SCREEN = True
F = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); FIG = HERE + '/figures/'
INK, INK2, OR = '#191919', '#666666', '#d9620a'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 13})
CM = matplotlib.colors.ListedColormap(plt.get_cmap('turbo')(np.linspace(.1, .95, 12))); VMAX = 240.


class Model:
    def __init__(s, name):
        z = np.load('%s/%s_ansys.npz' % (F, name)); s.z = z; s.X = z['X'].astype(float); s.U = z['U']; s.freq = z['freq']; s.gam = z['gam']
        s.b, s.u = s.grid(z['E'][z['M'] == 1]), s.grid(z['E'][z['M'] == 2]); s.ok = np.zeros(len(s.X), bool); s.ok[z['chk']] = True
        for a, b, m in ((0, 1, 4), (1, 2, 5), (2, 0, 6), (0, 3, 7), (1, 3, 8), (2, 3, 9)):          # middle nodes follow their two corner nodes
            e = z['E'][z['M'] == 1]; s.ok[e[:, m]] = s.ok[e[:, a]] & s.ok[e[:, b]]

    def grid(s, E):
        T = np.concatenate([E[:, [0, 1, 2, 4, 5, 6]], E[:, [0, 1, 3, 4, 8, 7]], E[:, [1, 2, 3, 5, 9, 8]], E[:, [0, 2, 3, 6, 9, 7]]])
        k = np.sort(T[:, :3], 1); _, i, n = np.unique(k, axis=0, return_index=True, return_counts=True); T = T[i[n == 1]]     # outer faces
        # outward direction is not needed (two-sided light); 4 flat triangles per face
        tri = np.concatenate([T[:, [0, 3, 5]], T[:, [3, 1, 4]], T[:, [5, 4, 2]], T[:, [3, 4, 5]]]); nn, inv = np.unique(tri, return_inverse=True)
        g = pv.PolyData(s.X[nn], np.hstack([np.full((len(tri), 1), 3), inv.reshape(-1, 3)]).ravel())
        return nn, g.compute_normals(cell_normals=True, point_normals=False, split_vertices=False, consistent_normals=True, auto_orient_normals=False)

    def draw(s, p, val=None, disp=None, unit=.35, cam=(1, 1.6, .75), vmax=VMAX, zoom=1.25, cm=CM):
        nn, g = s.b; g = g.copy(); g.clear_data()
        if disp is not None: g.points = s.X[nn] + disp[nn]
        if val is None: p.add_mesh(g, color='#a9bccd', smooth_shading=False)
        else:
            v = val[nn].astype(float).copy(); v[~s.ok[nn]] = np.nan; g['v'] = v
            p.add_mesh(g, scalars='v', clim=(0, vmax), cmap=cm, nan_color='#cfcfcf', show_scalar_bar=False, ambient=.35, diffuse=.7, specular=0)
        nn, g = s.u; g = g.copy(); g.clear_data()
        if disp is not None: g.points = s.X[nn] + disp[nn]
        if unit:
            p.add_mesh(g, color='#ead8c6', opacity=unit, lighting=False); p.add_mesh(g.extract_feature_edges(40, non_manifold_edges=False), color='#8a6a4a', line_width=2)
        p.set_background('white')


CAM = [(330, 470, 250), (0, 62, -8), (0, 0, 1)]
LOW = [(430, 470, 20), (0, 60, 5), (0, 0, 1)]                 # sees the ribs, where the stress is highest


def shot(m, size=(1080, 900), cam=CAM, **k):
    p = pv.Plotter(off_screen=True, window_size=size); m.draw(p, **k); p.camera_position = cam; p.camera.view_angle = 24
    p.enable_anti_aliasing('ssaa'); im = p.screenshot(None, return_img=True); p.close(); return im


def bar(fig, rect, vmax, label, cm=CM):
    ax = fig.add_axes(rect); c = matplotlib.colorbar.ColorbarBase(ax, cmap=cm, norm=matplotlib.colors.Normalize(0, vmax), orientation='horizontal')
    c.outline.set_visible(False); c.set_label(label, fontsize=13, color=INK2); return ax


if __name__ == '__main__':
    A, B = Model('SB_A_start'), Model('SB_B_light'); what = sys.argv[2] if len(sys.argv) > 2 else 'all'
    if what in ('all', 'stress'):
        fig = plt.figure(figsize=(10.8, 10.8), dpi=100)
        fig.text(.04, .945, 'One third of the mass,', fontsize=24, fontweight='bold', color=INK)
        fig.text(.04, .9, 'and still below the stress limit.', fontsize=24, fontweight='bold', color=OR)
        fig.text(.04, .835, 'Satellite equipment bracket with a 5 kg unit (box, half transparent), random vibration sideways (X).\n3-sigma von Mises stress from ANSYS, the same colours for both.', fontsize=13.5, color=INK2)
        for i, (m, t, s) in enumerate(((A, 'Start design: 757 g', '78 MPa'), (B, 'Light design: 240 g', '216 MPa'))):
            ax = fig.add_axes([.01 + .495 * i, .2, .485, .56]); ax.axis('off'); ax.imshow(shot(m, (1100, 1270), cam=LOW, val=m.z['vmX'], unit=.25))
            fig.text(.255 + .495 * i, .785, t, ha='center', fontsize=16, fontweight='bold', color=INK)
            fig.text(.255 + .495 * i, .165, 'highest %s' % s, ha='center', fontsize=15, color=INK)
        bar(fig, [.2, .095, .6, .022], VMAX, '3-sigma von Mises stress (MPa), limit 234 MPa')
        fig.text(.04, .018, 'Grey: next to the bolt washers and unit pads, not evaluated because the model is glued there.', fontsize=11.5, color=INK2)
        fig.savefig(FIG + '1_stress_start_light.png'); plt.close(fig)
    if what in ('all', 'modes'):
        fig = plt.figure(figsize=(12, 6.6), dpi=110)
        fig.text(.03, .93, 'How the light bracket moves: its first three vibration modes', fontsize=20, fontweight='bold', color=INK)
        fig.text(.03, .875, 'ANSYS, 5 kg unit on the bracket. Movement drawn much larger than real; colours show how much each part moves.', fontsize=12.5, color=INK2)
        for i in range(3):
            u = B.U[i]; a = np.linalg.norm(u, axis=1); d = u / a.max() * 16; p = pv.Plotter(off_screen=True, window_size=(900, 1000))
            for nn, g in (B.b, B.u):
                g = g.copy(); g.points = B.X[nn] + d[nn]; g['a'] = a[nn] / a.max()
                p.add_mesh(g, scalars='a', clim=(0, 1), cmap='viridis', show_scalar_bar=False, ambient=.35, diffuse=.7, opacity=1)
            p.add_mesh(B.u[1].extract_feature_edges(40, non_manifold_edges=False), color='#777777', line_width=2)
            p.set_background('white'); p.camera_position = CAM; p.camera.view_angle = 26; p.enable_anti_aliasing('ssaa')
            ax = fig.add_axes([.01 + .33 * i, .02, .32, .74]); ax.axis('off'); ax.imshow(p.screenshot(None, return_img=True)); p.close()
            fig.text(.17 + .33 * i, .79, 'Mode %d: %.0f Hz' % (i + 1, B.freq[i]), ha='center', fontsize=15, fontweight='bold', color=INK)
        fig.savefig(FIG + '5_mode_shapes.png'); plt.close(fig)
    if what in ('all', 'video'):
        G, PF, PG = 9810., [20., 50., 800., 2000.], [.026, .16, .16, .026]
        T, N, FPS, SEC = 1., 16384, 30, 14                                   # 1 s of random vibration, sampled 16384 times
        f = np.fft.rfftfreq(N, T / N); w = 2 * np.pi * f; on = (f >= 20) & (f <= 2000); rng = np.random.default_rng(11)
        amp = np.zeros(len(f)); amp[on] = np.sqrt(2 * np.exp(np.interp(np.log(f[on]), np.log(PF), np.log(PG))) / T)
        a = amp * np.exp(2j * np.pi * rng.random(len(f)))                      # base acceleration in g, one line per frequency
        t = np.arange(N) * T / N; tim = lambda s: np.fft.irfft(s * N / 2, N); base = tim(a); res = []
        for m in (A, B):
            W = 2 * np.pi * m.freq; q = np.array([tim(-g / (Wi**2 - w**2 + 2j * .05 * Wi * w) * a) for g, Wi in zip(m.gam[:, 0], W)]) * G
            qa = np.array([tim(w**2 * g / (Wi**2 - w**2 + 2j * .05 * Wi * w) * a) for g, Wi in zip(m.gam[:, 0], W)])
            res.append((q, base + m.U[:, int(m.z['ncg']) - 1, 0] @ qa))
        print('g rms: base %.1f, start %.1f, light %.1f' % (base.std(), res[0][1].std(), res[1][1].std()))
        n = FPS * SEC; span = .042; big = np.abs(res[1][1]); k0 = int(np.clip(big.argmax() - .6 * span * N, 0, N - span * N - 2)); idx = k0 + np.linspace(0, span * N, n).astype(int)
        ms = (t[idx] - t[idx[0]]) * 1000; mag = 60.
        fig = plt.figure(figsize=(10.8, 10.8), dpi=100)
        fig.text(.04, .945, 'Random vibration of a satellite bracket,', fontsize=22, fontweight='bold', color=INK)
        fig.text(.04, .905, 'about %d times slower than real.' % round(SEC / span, -1), fontsize=22, fontweight='bold', color=OR)
        fig.text(.04, .865, 'ANSYS modes, NASA test level (14.1 g rms), sideways. Movement drawn %d times larger. Colours: stress at that moment.' % mag, fontsize=11, color=INK2)
        ims = []
        for i, (m, tt) in enumerate(((A, 'Start design: 757 g'), (B, 'Light design: 240 g'))):
            ax = fig.add_axes([.01 + .495 * i, .335, .485, .475]); ax.axis('off'); ims.append(ax.imshow(np.zeros((760, 776, 3), np.uint8) + 255)); fig.text(.255 + .495 * i, .825, tt, ha='center', fontsize=15, fontweight='bold', color=INK)
        bar(fig, [.25, .305, .5, .016], VMAX, 'von Mises stress (MPa), limit 234 MPa')
        ax = fig.add_axes([.1, .075, .86, .15]); ax.spines[['top', 'right']].set_visible(False); ax.grid(color='#e6e6e6')
        for r, c, l in ((res[0], '#257de0', 'start design'), (res[1], OR, 'light design')): ax.plot(ms, r[1][idx], color=c, lw=1.8, label=l)
        ax.set_xlim(0, ms[-1]); ax.set_xlabel('Time (ms)', color=INK2); ax.set_ylabel('Unit (g)', color=INK2); ax.legend(loc='lower left', bbox_to_anchor=(0, .98), ncol=2, frameon=False, fontsize=12)
        cur = ax.axvline(0, color=INK, lw=2); fig.canvas.draw()
        plots = []
        for m in (A, B):
            p = pv.Plotter(off_screen=True, window_size=(776, 760)); p.set_background('white'); nn, g = m.b; g = g.copy(); g.clear_data(); g['v'] = np.zeros(len(nn))
            p.add_mesh(g, scalars='v', clim=(0, VMAX), cmap=CM, nan_color='#cfcfcf', show_scalar_bar=False, ambient=.35, diffuse=.7, specular=0)
            n2, g2 = m.u; g2 = g2.copy(); g2.clear_data(); p.add_mesh(g2, color='#ead8c6', opacity=.25, lighting=False); e0 = g2.copy(); e0['id'] = np.arange(len(n2)); e = e0.extract_feature_edges(40, non_manifold_edges=False); p.add_mesh(e, color='#8a6a4a', line_width=2)
            p.camera_position = LOW; p.camera.view_angle = 25; p.enable_anti_aliasing('ssaa'); p.show(auto_close=False); plots.append((p, nn, g, n2, g2, e, e['id'].astype(int)))
            m.Sb = m.z['S'][:, nn]; m.Ub = m.U[:, nn]; m.Uu = m.U[:, n2]; m.bad = ~m.ok[nn]
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1080', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', FIG + 'video_random_vibration.mp4'], stdin=subprocess.PIPE)
        only = [int(x) for x in sys.argv[3:]]
        for j, k in enumerate(idx):
            if only and j not in only: continue
            for m, (q, _), (p, nn, g, n2, g2, e, ei), im in zip((A, B), res, plots, ims):
                g.points = m.X[nn] + mag * np.tensordot(q[:, k], m.Ub, 1); g2.points = m.X[n2] + mag * np.tensordot(q[:, k], m.Uu, 1); e.points = g2.points[ei]
                x, y, z, xy, yz, zx = np.tensordot(q[:, k], m.Sb, 1).T; v = np.sqrt(.5 * ((x - y)**2 + (y - z)**2 + (z - x)**2) + 3 * (xy**2 + yz**2 + zx**2)); v[m.bad] = np.nan; g['v'] = v
                p.render(); im.set_data(p.screenshot(None, return_img=True))
            cur.set_xdata([ms[j]] * 2); fig.canvas.draw(); fr = np.asarray(fig.canvas.buffer_rgba())[..., :3]
            if only: plt.imsave('/tmp/fr%d.png' % j, fr)
            ff.stdin.write(fr.tobytes())
        ff.stdin.close(); ff.wait()
