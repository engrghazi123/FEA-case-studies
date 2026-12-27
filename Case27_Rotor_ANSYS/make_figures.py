# -*- coding: utf-8 -*-
"""Charts and video of the rotor runs:   python make_figures.py <folder with the ANSYS results> charts|frame|video <part> <parts>"""
import sys, os
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import rotor_check as R
from post_rotor import whirl, critical, SPD
INK, INK2, GRID, OR, BL, GR = '#191919', '#666666', '#e6e6e6', '#d9620a', '#257de0', '#2a9d5c'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 13, 'axes.edgecolor': '#b0b0b0', 'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})
F, WHAT = (sys.argv[1:] + ['res', 'charts'])[:2]; S = np.array(SPD, float)


def title(fig, a, b, sub, y=.945, dy=.045, fs=24): fig.text(.04, y, a, fontsize=fs, fontweight='bold', color=INK); fig.text(.04, y-dy, b, fontsize=fs, fontweight='bold', color=OR); fig.text(.04, y-dy-.033, sub, fontsize=13, color=INK2, va='top')


def shapes():
    a = np.genfromtxt(F + '/RO_E_shapes.csv', delimiter=','); out = []
    for j in (1, 3, 5, 7, 9):
        b = a[a[:, 0] == j]; Y, Z = b[:, 3] + 1j*b[:, 4], b[:, 5] + 1j*b[:, 6]; m = np.sqrt((abs(Y)**2 + abs(Z)**2).max()); q = np.imag(np.conj(Y)*Z).sum(); out.append((b[:, 2], Y/m, Z/m, 'forward' if q < 0 else 'backward'))
    return out


def rad(x):
    r = np.zeros(len(x)); z = [s[0] for s in R.SEC] + [R.END]
    for i, s in enumerate(R.SEC): r[(x*100 >= z[i] - 1e-3) & (x*100 <= z[i+1] + 1e-3)] = s[2]/2
    return r


def shaft(ax, sh, t, spin, amp=3.6):
    """the shaft at one moment of the whirl; every piece is one short cylinder that moves with the shape"""
    x, Y, Z, _ = sh; zs = [s[0] for s in R.SEC] + [R.END]; th = np.linspace(0, 2*np.pi, 25); e = np.exp(1j*t); y, z = np.real(Y*e)*amp, np.real(Z*e)*amp
    ax.plot([0, R.END], [0, 0], [0, 0], '--', color=INK2, lw=1)
    for i, s in enumerate(R.SEC):
        q = np.linspace(zs[i], zs[i+1], 4); cy, cz = np.interp(q, x*100, y), np.interp(q, x*100, z); r = s[2]/2; q2 = np.r_[q[0], q, q[-1]]; rr = np.r_[0, [r]*4, 0]; cy = np.r_[cy[0], cy, cy[-1]]; cz = np.r_[cz[0], cz, cz[-1]]
        ax.plot_surface(np.outer(q2, np.ones(25)), cy[:, None] + rr[:, None]*np.cos(th), cz[:, None] + rr[:, None]*np.sin(th), color='#9db7d5', linewidth=0, antialiased=False, shade=True, rcount=60, ccount=60, zorder=i + 2)
    v = zs[16]; c = [np.interp(v, x*100, q) for q in (y, z)]; ax.plot([v + .15], [c[0] + 3.1*np.cos(spin)], [c[1] + 3.1*np.sin(spin)], 'o', color=INK, ms=13, zorder=40)
    p = np.linspace(0, 2*np.pi, 80)
    for v, c in ((0., OR), (R.END, OR)): a, b = np.interp(v, x*100, Y.real) + 1j*np.interp(v, x*100, Y.imag), np.interp(v, x*100, Z.real) + 1j*np.interp(v, x*100, Z.imag); ax.plot(np.full(80, v), np.real(a*np.exp(1j*p))*amp, np.real(b*np.exp(1j*p))*amp, color=c, lw=2.6, zorder=50)
    ax.set_xlim(0, R.END); ax.set_ylim(-6, 6); ax.set_zlim(-6, 6); ax.set_box_aspect((35.5, 14, 14), zoom=1.02); ax.axis('off'); ax.view_init(18, -62)


def frame(t, SH, W):
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100); title(fig, 'A spinning shaft can whirl in two directions:', 'against the spin or with the spin.', 'ANSYS, natural whirl shapes of the test rotor at 60,000 rpm. Movement drawn much larger, orange = path of the shaft ends.\nThe black dot turns with the shaft and shows the spin.')
    for k, (j, tx) in enumerate(((0, 'First natural whirl: %s'), (1, 'Second natural whirl: %s'))):
        ax = fig.add_axes([-.02+.49*k, -.07, .56, .92], projection='3d', computed_zorder=False); ax.patch.set_alpha(0); shaft(ax, SH[j], t*W[j]/W[0], t*60000/W[0]); d = SH[j][3]; fig.text(.255+.49*k, .72, tx % (d + ', ' + ('against' if d == 'backward' else 'with') + ' the spin'), ha='center', fontsize=18, fontweight='bold', color=BL if d == 'backward' else GR); fig.text(.255+.49*k, .07, 'whirl speed {:,.0f} rpm'.format(round(W[j], -1)), ha='center', fontsize=16, color=INK)
    return fig


if __name__ == '__main__':
    os.makedirs('figures', exist_ok=True); A = whirl(F + '/RO_A_beam1.out'); Cc = whirl(F + '/RO_C_solid1.out', True)
    if WHAT == 'charts':
        fig, ax = plt.subplots(figsize=(10.8, 10.8), dpi=100); fig.subplots_adjust(left=.13, right=.95, top=.78, bottom=.09); title(fig, 'Which speeds make this rotor shake?', 'Every crossing with the orange line.', 'Natural whirl speeds of the rotor of Nelson and McVaugh (1976), bearings with cross stiffness.\nLines: ANSYS beam model. Dots: ANSYS 3D solid model.')
        for j in range(5): ax.plot(S/1000, A[:, j]/1000, color=BL if j % 2 == 0 else GR, lw=2.6); ax.plot(S/1000, Cc[:, j]/1000, 'o', color=BL if j % 2 == 0 else GR, mec=INK, mew=.7, ms=8)
        ax.plot([0, 72], [0, 72], color=OR, lw=2.4); cr = critical(S, A); ax.plot(cr/1000, cr/1000, 's', color=OR, ms=10, zorder=5); [ax.annotate('{:,.0f}'.format(round(c, -1)), (c/1000, c/1000), [(16.5, 9.9), (14.6, 18.2)][i] if i < 2 else (c/1000 + 1.6, c/1000 - 3.4), fontsize=12.5, fontweight='bold', color=OR, ha='right' if i == 1 else 'left') for i, c in enumerate(cr)]
        h = [plt.Line2D([], [], color=c, lw=2.6) for c in (BL, GR, OR)]; ax.legend(h, ['against the spin (backward)', 'with the spin (forward)', 'once per turn: unbalance excites the rotor'], loc='lower right', bbox_to_anchor=(1., .32), framealpha=.95, edgecolor='none')
        ax.set_xlim(0, 100); ax.set_ylim(0, 72); ax.grid(color=GRID); ax.set_axisbelow(True); ax.set_xlabel('Spin speed (1000 rpm)'); ax.set_ylabel('Natural whirl speed (1000 rpm)'); fig.savefig('figures/1_campbell.png')
        a = np.genfromtxt(F + '/RO_D_unbal_response.csv', skip_header=1); rpm = a[:, 0]*60; amp = lambda i: np.sqrt([np.linalg.eigvalsh(np.array([[q[0]**2 + q[1]**2, q[0]*q[2] + q[1]*q[3]], [q[0]*q[2] + q[1]*q[3], q[2]**2 + q[3]**2]]))[-1] for q in a[:, 1+4*i:5+4*i]])*1e6
        fig, ax = plt.subplots(figsize=(10.8, 10.8), dpi=100); fig.subplots_adjust(left=.13, right=.95, top=.78, bottom=.09); title(fig, 'A small unbalance of 10 g·mm:', 'large movement at the critical speeds.', 'Largest movement from the centre, ANSYS (lines) and a separate Python program (dots).\nUnbalance and bearing damping (1000 N·s/m) are assumed values.')
        z, M, G, D, K, d, b = R.build(C=np.eye(2)*1000.); n = len(z) - 1; f = np.arange(20, 1001, 20.); ow = []
        for q in f:
            w = 2*np.pi*q; H = np.zeros(len(M), complex); H[4*d] = 1e-5*w*w; H[4*d+1] = -1j*H[4*d]; u = np.linalg.solve(K - w*w*M + 1j*w*(D + w*G), H); ow.append([np.linalg.svd(np.array([[u[4*m].real, u[4*m].imag], [u[4*m+1].real, u[4*m+1].imag]]))[1][0]*1e6 for m in (d, n)])
        ow = np.array(ow)
        for i, k, c, l in ((0, 0, BL, 'at the disk'), (3, 1, OR, 'at the right shaft end')): y = amp(i); ax.semilogy(rpm/1000, y, color=c, lw=2.6, label=l); ax.semilogy(f*.06, ow[:, k], 'o', color=c, ms=6, mec=INK, mew=.6); print(l, 'max', y.max(), rpm[y.argmax()], 'ratio', (ow[:, k]/np.interp(f, a[:, 0], y)).min(), (ow[:, k]/np.interp(f, a[:, 0], y)).max())
        [ax.axvline(c/1000, color='#b0b0b0', ls='--', lw=1.3, zorder=0) for c in critical(S, A)]; ax.text(17, 330, 'dashed: critical speeds from the first chart', fontsize=11.5, color=INK2)
        ax.set_xlim(0, 60); ax.set_ylim(.05, 500); ax.grid(color=GRID); ax.legend(loc='lower right', framealpha=.95, edgecolor='none'); ax.set_xlabel('Spin speed (1000 rpm)'); ax.set_ylabel('Movement from the centre (µm)'); fig.savefig('figures/2_unbalance.png'); print('crit', cr, critical(S, Cc)); print('solid/beam', (Cc/A).round(3)[[0, 6, -1]])
    else:
        SH = shapes(); W = A[SPD.index(60000)]; print([s[3] for s in SH])
        if WHAT == 'frame': frame(float(sys.argv[3]), SH, W).savefig('/tmp/rf.png')
        elif WHAT == 'picture':
            fig = frame(.6, SH, W); fig.savefig('figures/3_whirl_shapes.png')
        else:
            os.makedirs('/tmp/rfr', exist_ok=True); w, nw = int(sys.argv[3]), int(sys.argv[4])
            for i in range(w, 300, nw): fig = frame(2*np.pi*i/75., SH, W); fig.savefig('/tmp/rfr/%03d.png' % i); plt.close(fig)
