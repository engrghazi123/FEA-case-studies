"""L24 charts: Campbell diagram (rotating + fixed frame), disc stresses vs closed form, NLGEOM lesson.
Usage: python make_L24_charts.py <results folder> <figure folder>   (disc_theory.py next to this file)"""
import sys, os, math
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import disc_theory as dt
RES, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
A, B, T, E, NU, RHO = 50.0, 250.0, 4.0, 210000.0, 0.3, 7.85e-9
COL = ['#7f7f7f', '#8c564b', '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd']

def fe_table(fn):
    d = pd.read_csv(os.path.join(RES, fn))
    d = d[(d.out_of_plane_frac > 0.9) & (d.s_circ == 0) & (d.n_diam <= 6)]
    return d.sort_values('f_rot_Hz').groupby(['rpm', 'n_diam']).first().reset_index()

def southwell(fe, n):
    """least-squares fit f^2 = f0^2 + B (rpm/60)^2 to the FE points of mode n; critical rpm = 60 f0 / sqrt(n^2 - B)."""
    q = fe[fe.n_diam == n]
    X = np.c_[np.ones(len(q)), (q.rpm / 60.0) ** 2]
    c, *_ = np.linalg.lstsq(X, q.f_rot_Hz ** 2, rcond=None)
    f0sq, Bs = c
    resid = np.sqrt(X @ c) / q.f_rot_Hz - 1
    rc = 60 * math.sqrt(f0sq) / math.sqrt(n * n - Bs) if n * n > Bs else float('nan')
    return math.sqrt(f0sq), Bs, rc, np.abs(resid).max()

def ritz_crit(n):
    from scipy.optimize import brentq
    g = lambda rpm: dt.ritz_freqs(n, rpm, A, B, T, E, NU, RHO)[0] - n * rpm / 60
    try: return brentq(g, 100, 40000)
    except ValueError: return float('nan')

fe = fe_table('L24_freq_CAMP_M.csv')
rg = np.linspace(0, 11000, 111)
ritz = {n: np.array([dt.ritz_freqs(n, r, A, B, T, E, NU, RHO)[0] for r in rg]) for n in range(7)}
rows = []
for n in range(7):
    f0, Bs, rc, res = southwell(fe, n)
    rows.append((n, f0, Bs, rc, ritz_crit(n), res))
tab = pd.DataFrame(rows, columns=['n', 'f0_FE_Hz', 'Southwell_B_FE', 'crit_rpm_FE', 'crit_rpm_Ritz', 'fit_resid_max'])
for k in ('C', 'F'):
    fk = fe_table('L24_freq_CAMP_%s.csv' % k)
    tab['crit_rpm_FE_' + k] = [southwell(fk, n)[2] for n in range(7)]
tab.to_csv(os.path.join(OUT, 'L24_critical_speeds.csv'), index=False)
print(tab.to_string())

# ---------- 1. Campbell ----------
fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 6))
for n in range(7):
    q = fe[fe.n_diam == n]
    a1.plot(rg, ritz[n], '-', color=COL[n], lw=1.3)
    a1.plot(q.rpm, q.f_rot_Hz, 'o', color=COL[n], ms=6, mfc='white', mew=1.6, label='n = %d' % n)
    if n >= 1:
        a1.plot(rg, n * rg / 60, ':', color=COL[n], lw=1)
    rc = tab.crit_rpm_FE[n]
    if n >= 2 and rc == rc:
        a1.plot(rc, n * rc / 60, '*', color='k', ms=13, zorder=5)
        a1.annotate('%.0f rpm' % rc, (rc, n * rc / 60), xytext=(10, -14), textcoords='offset points', fontsize=8.5, bbox=dict(fc='white', ec='none', alpha=0.8, pad=1))
    # fixed frame
    a2.plot(rg, ritz[n] + n * rg / 60, '-', color=COL[n], lw=1.3)
    if n >= 1:
        a2.plot(rg, np.abs(ritz[n] - n * rg / 60), '--', color=COL[n], lw=1.3)
        a2.plot(q.rpm, np.abs(q.f_rot_Hz - n * q.rpm / 60), 's', color=COL[n], ms=5, mfc='white', mew=1.4)
    a2.plot(q.rpm, q.f_rot_Hz + n * q.rpm / 60, 'o', color=COL[n], ms=5, mfc='white', mew=1.4)
    if n >= 2 and rc == rc:
        a2.plot(rc, 0, '*', color='k', ms=13, zorder=5, clip_on=False)
a1.set(xlim=(0, 11000), ylim=(0, 1000), xlabel='speed (rpm)', ylabel='frequency in the rotating disc (Hz)',
       title='(a) Rotating frame: spin stiffens every mode\nlines Ritz, circles Abaqus; dotted: n x speed; star = critical speed')
a1.legend(loc='upper left', fontsize=9, ncol=2, title='nodal diameters')
a2.set(xlim=(0, 11000), ylim=(0, 1000), xlabel='speed (rpm)', ylabel='frequency seen from the fixed frame (Hz)',
       title='(b) Fixed frame: forward (solid) and backward (dashed) waves\nbackward wave reaches 0 Hz = stands still = critical speed')
for a in (a1, a2): a.grid(alpha=0.3)
fig.suptitle('L24 – steel disc 500 mm, 4 mm thick, clamped at a 100 mm bore: Campbell diagram (Abaqus mesh M vs Rayleigh-Ritz)', fontsize=12)
fig.tight_layout(rect=(0, 0, 1, 0.95)); fig.savefig(os.path.join(OUT, 'chart_L24_campbell.png'), dpi=150); plt.close(fig)

# ---------- 2. stresses ----------
fig, axs = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True)
r = np.linspace(A, B, 300); w = 6000 * 2 * math.pi / 60
mk = {'C': ('^', 8), 'M': ('s', 6), 'F': ('o', 4)}
for ax, (job, bore, ttl) in zip(axs, [('FREE', 'free', '(a) free bore (classical closed form)'),
                                     ('CAMP', 'clamped', '(b) clamped bore (same general solution, u(a) = 0)')]):
    sr, st, _ = dt.disc_stress(r, A, B, E, NU, RHO, w, bore)
    ax.plot(r, st, '-', color='#d62728', lw=1.6, label='hoop, theory'); ax.plot(r, sr, '-', color='#1f77b4', lw=1.6, label='radial, theory')
    for k in ('C', 'M', 'F'):
        q = pd.read_csv(os.path.join(RES, 'L24_stress_%s_%s.csv' % (job, k)))
        m, s = mk[k]
        ax.plot(q.r_mm, q.st_FE, m, color='#d62728', ms=s, mfc='none', label='hoop, Abaqus mesh %s' % k)
        ax.plot(q.r_mm, q.sr_FE, m, color='#1f77b4', ms=s, mfc='none', label='radial, Abaqus mesh %s' % k)
    ax.set(xlabel='radius r (mm)', title=ttl, xlim=(40, 260)); ax.grid(alpha=0.3)
axs[0].set_ylabel('stress at 6000 rpm (MPa)'); axs[0].legend(fontsize=8, ncol=2)
fig.suptitle('L24 – stresses in the spinning disc: Abaqus (element centroids, 3 meshes) vs closed form', fontsize=12)
fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(os.path.join(OUT, 'chart_L24_stress.png'), dpi=150); plt.close(fig)

# ---------- 3. NLGEOM lesson ----------
nl = fe_table('L24_freq_CAMP_M_NONLG.csv')
ns = np.arange(7); wdt = 0.27
yes = [fe[(fe.rpm == 9000) & (fe.n_diam == n)].f_rot_Hz.iloc[0] for n in ns]
no = [nl[(nl.rpm == 9000) & (nl.n_diam == n)].f_rot_Hz.iloc[0] for n in ns]
rz = [dt.ritz_freqs(n, 9000, A, B, T, E, NU, RHO)[0] for n in ns]
fig, ax = plt.subplots(figsize=(10, 5.2))
ax.bar(ns - wdt, rz, wdt, color='#bbbbbb', label='Ritz, spinning disc (9000 rpm)')
ax.bar(ns, yes, wdt, color='#1f77b4', label='Abaqus, static step NLGEOM=YES')
ax.bar(ns + wdt, no, wdt, color='#d62728', label='Abaqus, static step NLGEOM=NO')
for n in ns:
    ax.text(n + wdt, no[n] + 12, '%+.0f%%' % (100 * (no[n] / rz[n] - 1)), ha='center', fontsize=8.5, color='#d62728')
ax.set(xticks=ns, xlabel='nodal diameters n', ylabel='frequency at 9000 rpm, rotating frame (Hz)',
       title='L24 – the frequency step sees the spin only with NLGEOM=YES in the static step\n'
             '(NLGEOM=NO gives the 0 rpm frequencies: critical speed for n = 2 at about 3080 rpm instead of about 4730 rpm)')
ax.legend(fontsize=9); ax.grid(axis='y', alpha=0.3)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'chart_L24_nlgeom.png'), dpi=150); plt.close(fig)
