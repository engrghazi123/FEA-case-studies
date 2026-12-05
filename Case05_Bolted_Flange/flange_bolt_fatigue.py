# -*- coding: utf-8 -*-
"""Case 05, L7: bolt FATIGUE from the bolt-force curves (perfect flange, tapered gaps, Schmidt-Neuper).
No Abaqus. Run: python flange_bolt_fatigue.py   (in Case05_Bolted_Flange, needs results_flange/flange_curve_*.csv)

Load: the wall force per bolt segment goes up and down between 0 and Z_max (constant amplitude), Z_max = 100 ... 1500 kN.
Bolt stress range: d_sigma = (F_bolt(Z_max) - F_bolt(0)) / A_s, axial only (bolt bending not included).
  A_s = 2676 mm2 (tensile stress area of M64 x 6, ISO 898-1).
S-N curve: EN 1993-1-9, Table 8.1, detail 50 (bolts in tension), with the size factor k_s = (30/d)^0.25 for d > 30 mm:
  d_sigma_C = 50 k_s at 2e6 cycles, slope m = 3 down to d_sigma_D = 0.737 d_sigma_C (5e6), then m = 5 down to the
  cut-off d_sigma_L = 0.549 d_sigma_D (1e8); below the cut-off: no damage (infinite life).
Writes results_flange/bolt_fatigue.csv and figures/chart_flange_bolt_fatigue.png"""
import csv, os, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

AS = 2676.0
D_BOLT = 64.0
KS = (30.0 / D_BOLT) ** 0.25
SC = 50.0 * KS                    # 41.4 MPa
SD = 0.737 * SC
SL = 0.549 * SD
FV = 1680.0
A_, B_, P, Q = 150.0, 120.0, 0.17, 0.83
LAM = (0.7 * A_ + B_) / (0.7 * A_)
Z1 = (A_ - 0.5 * B_) / (A_ + B_) * FV
Z2 = FV / (LAM * Q)


def sn(z):
    if z <= Z1:
        return FV + P * z
    if z <= Z2:
        f1, f2 = FV + P * Z1, LAM * Z2
        return f1 + (f2 - f1) * (z - Z1) / (Z2 - Z1)
    return LAM * z


def life(ds):
    if ds <= SL:
        return float('inf')
    if ds >= SD:
        return 2e6 * (SC / ds) ** 3
    return 5e6 * (SD / ds) ** 5


def curve(job):
    pts = sorted(set((float(r['Z_kN']), float(r['bolt_force_kN_SF1']))
                     for r in csv.DictReader(open('results_flange/flange_curve_%s.csv' % job))
                     if float(r['bolt_force_kN_SF1']) > 0 and float(r['Z_kN']) >= 0))
    def f(z):
        for a, b in zip(pts, pts[1:]):
            if a[0] <= z <= b[0]:
                t = (z - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0.0
                return a[1] + t * (b[1] - a[1])
        raise ValueError(z)
    return f


CASES = [('FL_GAP_OUT_2', 'gap 2 mm at the shell side', '#e8710a', '-'),
         ('FL_GAP_OUT_1', 'gap 1 mm at the shell side', '#e8710a', '--'),
         ('FL_TENSION', 'perfect flange (no gap)', '#191919', '-'),
         ('FL_GAP_IN_1', 'gap 1 mm at the flange tip', '#257de0', '--'),
         ('FL_GAP_IN_2', 'gap 2 mm at the flange tip', '#257de0', '-')]
F = dict((j, curve(j)) for j, _, _, _ in CASES)
ZS = [100.0 * k for k in range(1, 16)]
rows = []
for z in ZS:
    r = {'Z_max_kN': z}
    for j, _, _, _ in CASES + [('SN', '', '', '')]:
        dF = (sn(z) - sn(0.0)) if j == 'SN' else (F[j](z) - F[j](0.0))
        ds = dF * 1e3 / AS
        r[j + '_dsigma'] = ds
        r[j + '_N'] = life(ds)
    rows.append(r)
os.makedirs('figures', exist_ok=True)
with open('results_flange/bolt_fatigue.csv', 'w') as f:
    cols = ['Z_max_kN'] + [j + s for j in [c[0] for c in CASES] + ['SN'] for s in ('_dsigma', '_N')]
    f.write('# bolt stress range (MPa) and cycles to failure, EN 1993-1-9 detail 50 x k_s = %.3f (dsigma_C %.1f, D %.1f, L %.1f MPa), A_s = %.0f mm2\n'
            % (KS, SC, SD, SL, AS))
    f.write(','.join(cols) + '\n')
    for r in rows:
        f.write(','.join(('%.0f' % r[c]) if c == 'Z_max_kN' else ('%.4g' % r[c]) for c in cols) + '\n')
print('k_s %.3f  dsigma_C %.2f  D %.2f  L %.2f MPa' % (KS, SC, SD, SL))
for r in rows:
    print('Z %5.0f ' % r['Z_max_kN'] + '  '.join('%s %6.1f MPa N %9.3g' % (j[3:], r[j + '_dsigma'], r[j + '_N'])
                                              for j in [c[0] for c in CASES] + ['SN']))

INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 13, 'axes.edgecolor': '#b0b0b0',
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.spines.top': False, 'axes.spines.right': False})
fig, ax = plt.subplots(figsize=(10.8, 13.5), dpi=100)
fig.subplots_adjust(left=0.13, right=0.95, top=0.78, bottom=0.17)
zz = [10.0 * k for k in range(20, 151)]
for j, lab, col, ls in CASES:
    ns = [life((F[j](z) - F[j](0.0)) * 1e3 / AS) for z in zz]
    ax.plot([z for z, n in zip(zz, ns) if n < 1e12], [n for n in ns if n < 1e12], color=col, lw=3, ls=ls, label=lab)
ns = [life((sn(z) - sn(0.0)) * 1e3 / AS) for z in zz]
ax.plot([z for z, n in zip(zz, ns) if n < 1e12], [n for n in ns if n < 1e12], color='#9c9c9c', lw=3, ls=':',
        label='Schmidt-Neuper hand method')
ax.set_yscale('log')
ax.set_xlim(200, 1500); ax.set_ylim(1e4, 1e9)
ax.set_xlabel('Largest wall force per bolt segment, Z_max (kN)   (load cycles 0 -> Z_max -> 0)', fontsize=13.5)
ax.set_ylabel('Bolt fatigue life (cycles to failure)', fontsize=14)
ax.grid(color=GRID, which='major'); ax.set_axisbelow(True)
ax.legend(loc='upper right', frameon=False, fontsize=12.5)
fig.text(0.04, 0.955, 'How a 2 mm flange gap changes', fontsize=25, fontweight='bold', color=INK)
fig.text(0.04, 0.917, 'the fatigue life of the bolt.', fontsize=25, fontweight='bold', color='#e8710a')
fig.text(0.04, 0.845, 'M64 bolts, preload 1680 kN, bolt forces from the Abaqus flange segment (perfect and tapered gaps).\n'
         'Bolt S-N curve EN 1993-1-9 detail 50 with the size factor for M64. Axial bolt stress only.', fontsize=13.5,
         color=INK2)
def z_cut(j):
    lo, hi = 0.0, 1500.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        ds = ((sn(mid) - sn(0.0)) if j == 'SN' else (F[j](mid) - F[j](0.0))) * 1e3 / AS
        lo, hi = (mid, hi) if ds < SL else (lo, mid)
    return 0.5 * (lo + hi)
ZC = dict((j, z_cut(j)) for j in [c[0] for c in CASES] + ['SN'])
with open('results_flange/bolt_fatigue.csv', 'a') as f:
    f.write('# Z_max below which the bolt stress range is under the cut-off (no damage): ' +
            ', '.join('%s %.0f kN' % (j, ZC[j]) for j in ZC) + '\n')
print('cut-off Z_max:', ', '.join('%s %.0f' % (j, ZC[j]) for j in ZC))
A_WALL = 80.0 * 2.0 * math.pi * (3000.0 - 40.0) / 140.0
for j, _, col, _ in CASES:
    ax.axvline(ZC[j], color=col, lw=0.8, ls=':', ymax=0.04)
fig.text(0.04, 0.035, 'Load cycles 0 -> Z_max -> 0, constant amplitude (Z = 1500 kN is a wall stress of %.0f MPa). Below Z_max = %.0f kN\n'
         '(perfect flange) or %.0f kN (2 mm gap at the shell side) the bolt stress range is under the cut-off limit (%.1f MPa):\n'
         'unlimited life. Real towers see a spectrum of loads: this compares the cases, it is not a life prediction.'
         % (1500e3 / A_WALL, ZC['FL_TENSION'], ZC['FL_GAP_OUT_2'], SL), fontsize=11.5, color=INK2)
fig.savefig('figures/chart_flange_bolt_fatigue.png')
