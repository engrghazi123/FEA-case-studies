"""L23 charts: collapse tests (Xu et al. 2022) vs Abaqus vs DNV-OS-F101 eq 5.11, DNV sweep, ring shapes, load paths.
Usage: python make_L23_charts.py <results_final folder> <figure folder>   (needs pipe_collapse.py next to it)"""
import sys, os, csv, math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pipe_collapse as pc

RES, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
rows = {r['job']: r for r in csv.DictReader(open(os.path.join(RES, 'L23_results_final.csv')))}
XU_FE = {'F1': 4.36, 'F2': 8.85, 'R1': 14.78, 'R2': 8.65, 'R3': 7.99, 'R4': 6.91, 'R5': 4.10, 'R6': 2.05,
         'R7': 1.25, 'R8': 1.09, 'R9': 0.70}          # Xu et al. 2022 Table 3, their FE
C_TEST, C_FE, C_DNV, C_XU = '#222222', '#1f6fb4', '#d9661f', '#8a8a8a'

# ---------- 1. tests ----------
names = [n for (n, *_r) in pc.XU]
names.sort(key=lambda n: float(rows['XU_' + n]['D_t']))
dt = np.array([float(rows['XU_' + n]['D_t']) for n in names])
pt = np.array([float(rows['XU_' + n]['pc_test_MPa']) for n in names])
pf = np.array([float(rows['XU_' + n]['pc_FE_MPa']) for n in names])
pd = np.array([float(rows['XU_' + n]['pc_DNV_MPa']) for n in names])
px = np.array([XU_FE[n] for n in names])
fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5.4), gridspec_kw=dict(width_ratios=[1, 1.25]))
a1.semilogy(dt, pt, 'o', color=C_TEST, ms=8, mfc='white', mew=2, label='test (Xu et al. 2022)')
a1.semilogy(dt, pf, 's', color=C_FE, ms=6, label='Abaqus, this work')
a1.semilogy(dt, pd, '^', color=C_DNV, ms=6, label='DNV-OS-F101 eq 5.11')
for n, x, y in zip(names, dt, pt):
    a1.annotate(n, (x, y), xytext=(5, 5), textcoords='offset points', fontsize=8)
a1.set_xlabel('D/t'); a1.set_ylabel('collapse pressure (MPa)')
a1.set_title('11 collapse tests: pressure vs D/t')
a1.grid(True, which='both', alpha=0.3); a1.legend(fontsize=9, loc='upper right')
x = np.arange(len(names)); w = 0.27
a2.bar(x - w, pf / pt, w, color=C_FE, label='Abaqus / test')
a2.bar(x, pd / pt, w, color=C_DNV, label='DNV eq 5.11 / test')
a2.bar(x + w, px / pt, w, color=C_XU, label='Xu et al. FE / test')
a2.axhline(1.0, color='k', lw=1)
a2.set_xticks(x); a2.set_xticklabels(['%s\nD/t %.0f\nf0 %.2f%%' % (n, d, float(rows['XU_' + n]['f0_pct']))
                                      for n, d in zip(names, dt)], fontsize=7.5)
a2.set_ylim(0.75, 1.15); a2.set_ylabel('ratio to the test')
a2.set_title('Ratio to the test (1.0 = exact)')
a2.legend(fontsize=8.5, ncol=3, loc='upper center'); a2.grid(True, axis='y', alpha=0.3)
fig.suptitle('Subsea pipe collapse under outside pressure: Abaqus Riks and DNV-OS-F101 against 11 tests '
             '(SS304 and Q345 pipes)', fontsize=12)
fig.tight_layout(rect=(0, 0, 1, 0.94))
fig.savefig(os.path.join(OUT, 'chart_L23_tests.png'), dpi=140); plt.close(fig)
print('tests: Abaqus/test %.3f-%.3f mean %.3f; DNV/test %.3f-%.3f mean %.3f; XuFE/test mean %.3f'
      % ((pf / pt).min(), (pf / pt).max(), (pf / pt).mean(), (pd / pt).min(), (pd / pt).max(), (pd / pt).mean(),
         (px / pt).mean()))

# ---------- 2. DNV sweep ----------
E, FY, D = pc.EPP_E, pc.EPP_FY, pc.EPP_D
fig, (b1, b2) = plt.subplots(1, 2, figsize=(13, 5.2))
dts = np.linspace(13, 47, 200)
b1.plot(dts, [pc.dnv_pc(D, D / q, 0.005, E, FY)[0] / (FY * 2 / q) for q in dts], '-', color=C_DNV,
        label='DNV-OS-F101 eq 5.11 (f0 0.5 %)')
b1.plot(dts, [pc.dnv_pc(D, D / q, 0.005, E, FY)[1] / (FY * 2 / q) for q in dts], ':', color='0.5',
        label='elastic collapse p_el (eq 5.12)')
sw = [rows['EPP_Dt%d_f050' % q] for q in (15, 20, 25, 30, 35, 40, 45)]
q = np.array([float(r['D_t']) for r in sw]); pfe = np.array([float(r['pc_FE_MPa']) for r in sw])
ppl = FY * 2 / q
b1.plot(q, pfe / ppl, 's', color=C_FE, ms=7, label='Abaqus, this work')
for qq, v, r in zip(q, pfe / ppl, sw):
    b1.annotate('%.2f' % (float(r['pc_FE_MPa']) / float(r['pc_DNV_MPa'])), (qq, v), xytext=(0, 8),
                textcoords='offset points', ha='center', fontsize=8, color=C_FE)
b1.axhline(1.0, color='k', lw=0.8)
b1.text(46.5, 1.01, 'plastic limit p_p (eq 5.13)', ha='right', va='bottom', fontsize=8)
b1.set_ylim(0, 1.25); b1.set_xlabel('D/t'); b1.set_ylabel('collapse pressure / p_p')
b1.set_title('Long pipe (20 D), fy 450 MPa, elastic - perfectly plastic\n(numbers = Abaqus / DNV)', fontsize=10.5)
b1.legend(fontsize=8.5, loc='lower left'); b1.grid(True, alpha=0.3)
fs = np.linspace(0.0, 2.2, 200)
b2.plot(fs, [pc.dnv_pc(D, D / 25.0, f / 100, E, FY)[0] for f in fs], '-', color=C_DNV,
        label='DNV eq 5.11 (f0 taken as at least 0.5 %, eq 5.14)')
# the formula without the 0.5 % floor (for reference only)
def pc_nofloor(f0):
    t = D / 25.0
    pel = 2 * E * (t / D) ** 3 / (1 - pc.NU ** 2); pp = FY * 2 * t / D
    g = lambda p: (p - pel) * (p * p - pp * pp) - p * pel * pp * f0 * D / t
    lo, hi = 0.0, min(pel, pp)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if g(lo) * g(mid) <= 0: hi = mid
        else: lo = mid
    return 0.5 * (lo + hi)
b2.plot(fs, [pc_nofloor(max(f, 1e-9) / 100) for f in fs], '--', color=C_DNV, alpha=0.5,
        label='eq 5.11 without the 0.5 % floor')
fr = [rows[j] for j in ('EPP_Dt25_f025', 'EPP_Dt25_f050', 'EPP_Dt25_f100', 'EPP_Dt25_f150', 'EPP_Dt25_f200')]
b2.plot([float(r['f0_pct']) for r in fr], [float(r['pc_FE_MPa']) for r in fr], 's', color=C_FE, ms=7,
        label='Abaqus, this work')
b2.set_xlabel('ovality f0 (%)'); b2.set_ylabel('collapse pressure (MPa)')
b2.set_title('Effect of ovality, D/t 25', fontsize=10.5)
b2.set_xlim(0, 2.2); b2.legend(fontsize=8.5); b2.grid(True, alpha=0.3)
fig.suptitle('DNV-OS-F101 system collapse check against Abaqus (X65-type pipe, D 323.9 mm)', fontsize=12)
fig.tight_layout(rect=(0, 0, 1, 0.94))
fig.savefig(os.path.join(OUT, 'chart_L23_dnv_sweep.png'), dpi=140); plt.close(fig)
print('sweep FE/DNV:', ', '.join('%.0f:%.3f' % (qq, v) for qq, v in zip(q, pfe / np.array([float(r['pc_DNV_MPa']) for r in sw]))))
print('f0 FE/DNV:', ', '.join('%s:%.3f' % (r['f0_pct'], float(r['pc_FE_MPa']) / float(r['pc_DNV_MPa'])) for r in fr))


# ---------- 3. ring shapes (same scale) ----------
def ring(job):
    fr = {}
    for r in csv.DictReader(open(os.path.join(RES, job + '_ring.csv'))):
        fr.setdefault((int(r['frame']), int(r['increment'])), []).append(
            (float(r['x0']), float(r['y0']), float(r['ux']), float(r['uy'])))
    keys = sorted(fr)
    return [(k[1], np.array(fr[k])) for k in keys]


def full(x, y):      # quarter (0-90 deg) -> full ring by the two symmetry planes
    X = np.concatenate([x, -x[::-1], -x, x[::-1]]); Y = np.concatenate([y, y[::-1], -y, -y[::-1]])
    return X, Y


CASES = [('XU_R1', 'R1, D/t 24'), ('XU_R2', 'R2, D/t 35'), ('XU_R6', 'R6, D/t 57'), ('XU_R9', 'R9, D/t 82, f0 2.4 %')]
MAG = 5.0
fig, axs = plt.subplots(2, 4, figsize=(15, 9.0))
for c, (job, title) in enumerate(CASES):
    fr = ring(job)
    r_ = rows[job]
    D_ = float(r_['D_mm'])
    for rowi, (inc, a) in enumerate(fr[:2]):
        ax = axs[rowi, c]
        x0, y0, ux, uy = a.T
        s = MAG if rowi == 0 else 1.0
        X0, Y0 = full(x0 / (D_ / 2), y0 / (D_ / 2))
        X1, Y1 = full((x0 + s * ux) / (D_ / 2), (y0 + s * uy) / (D_ / 2))
        ax.plot(X0, Y0, '--', color='0.6', lw=1)
        ax.plot(X1, Y1, '-', color=C_FE if rowi == 0 else '#b22222', lw=2)
        ax.set_aspect('equal'); ax.set_xlim(-1.25, 1.25); ax.set_ylim(-1.25, 1.25)
        ax.set_xticks([]); ax.set_yticks([])
        u_top = -uy[-1]
        lab = ('near the peak (increment %d), displacement x %.0f' % (inc, MAG)) if rowi == 0 else \
            ('end of the run (increment %d), true scale' % inc)
        lab += '\nminor axis in by %.2f mm = %.3f D' % (u_top, u_top / D_)
        ax.set_title('%s\n%s' % (title, lab) if rowi == 0 else lab, fontsize=9.5)
fig.suptitle('Cross-section at mid-length (outer surface), the same scale in each row; dashed = initial oval shape\n'
             'all four pipes collapse in the oval (n = 2) mode: the minor axis flattens, the major axis grows; '
             'every run stops at 0.05 D',
             fontsize=11.5)
fig.subplots_adjust(left=0.02, right=0.98, top=0.83, bottom=0.03, hspace=0.32, wspace=0.08)
fig.savefig(os.path.join(OUT, 'chart_L23_ring_compare.png'), dpi=130); plt.close(fig)

# ---------- 4. load paths ----------
fig, ax = plt.subplots(figsize=(8.5, 5.4))
cm = plt.get_cmap('viridis')
for i, n in enumerate(names):
    job = 'XU_' + n
    cur = list(csv.DictReader(open(os.path.join(RES, job + '_curve.csv'))))
    p = np.array([float(r['p_MPa']) for r in cur]); u = -np.array([float(r['u2_minor_axis_mm']) for r in cur])
    D_ = float(rows[job]['D_mm'])
    ax.plot(u / D_ * 100, p / float(rows[job]['pc_test_MPa']), '-', color=cm(i / (len(names) - 1)), lw=1.6,
            label='%s (D/t %.0f)' % (n, float(rows[job]['D_t'])))
ax.axhline(1.0, color='k', lw=0.8)
ax.set_xlim(0, 5); ax.set_ylim(0, 1.1)
ax.set_xlabel('inward displacement of the minor axis / D (%)'); ax.set_ylabel('pressure / test collapse pressure')
ax.set_title('Abaqus Riks load paths of the 11 test pipes: a clear peak, then the load falls')
ax.legend(fontsize=7.5, ncol=2, loc='lower right'); ax.grid(True, alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(OUT, 'chart_L23_load_paths.png'), dpi=140); plt.close(fig)
print('done')
