"""L2: How long does it last?  Fatigue crack growth (BS 7910 two-stage law) in the Case 04 SENB specimen,
from a/W = 0.1 until the crack reaches the critical length of L1 (BS 7910 / R6 Option 1 FAD).
Python 3 only (no Abaqus).
Usage: python crack_growth.py         -> results_fad_growth/growth_*.csv and growth_summary.txt"""
import math, os
import crack_inputs as ci

OUT = 'results_fad_growth'
P_MAX, R = 20000.0, 0.5            # load cycle 10 kN -> 20 kN; R = 0.5 matches the R >= 0.5 growth law
P_MIN = R * P_MAX
DP = P_MAX - P_MIN
A0 = 0.1 * ci.W                    # starting crack 5 mm
lines = []


def log(s=''):
    print(s); lines.append(s)


def life(Ksol, a_end, da=0.01, record=False):
    """N = integral of da / (da/dN) from A0 to a_end, Simpson's rule on equal steps (about da mm)."""
    n = max(2, int(math.ceil((a_end - A0) / da)))
    if n % 2: n += 1
    h = (a_end - A0) / n
    g = [1.0 / ci.dadn(Ksol(A0 + i * h, DP)) for i in range(n + 1)]
    N = 0.0; hist = [(A0, 0.0)]
    for i in range(0, n, 2):
        N += h / 3.0 * (g[i] + 4 * g[i + 1] + g[i + 2])
        if record: hist.append((A0 + (i + 2) * h, N))
    return (N, hist) if record else N


# ---------------- 1. Check the integrator on a case with an exact answer ----------------
# Centre crack in a wide plate, K = ds*sqrt(pi a), one-stage Paris law:
# N = [a0^(1-m/2) - af^(1-m/2)] / [(m/2 - 1) A (ds sqrt(pi))^m]
log('L2  Fatigue crack growth, SENB W = %g, B = %g, S = %g mm, S355' % (ci.W, ci.B, ci.S))
log('Load cycle %.0f -> %.0f kN (R = %.1f), start crack a0 = %.1f mm (a/W = 0.1)' % (P_MIN / 1e3, P_MAX / 1e3, R, A0))
log('Growth law: BS 7910 two-stage mean curve, air, R >= 0.5 (mm/cycle, N/mm^1.5):')
p = ci.PARIS
log('  stage A: %.2e dK^%.2f  for dK < %g ;  stage B: %.2e dK^%.2f' % (p['A1'], p['m1'], p['dK_T'], p['A2'], p['m2']))
log('  the two stages meet at dK = %g: A gives %.3e, B gives %.3e mm/cycle (should be about equal)'
    % (p['dK_T'], p['A1'] * p['dK_T'] ** p['m1'], p['A2'] * p['dK_T'] ** p['m2']))
log('  exact meeting point: dK = %.1f N/mm^1.5' % ((p['A2'] / p['A1']) ** (1.0 / (p['m1'] - p['m2']))))
A, m, ds, a0, af = p['A2'], p['m2'], 100.0, 2.0, 20.0
exact = (a0 ** (1 - m / 2) - af ** (1 - m / 2)) / ((m / 2 - 1) * A * (ds * math.sqrt(math.pi)) ** m)
n = 2000; h = (af - a0) / n
num = sum(h / 3 * (f0 + 4 * f1 + f2) for f0, f1, f2 in
          [[1 / (A * (ds * math.sqrt(math.pi * (a0 + (i + k) * h))) ** m) for k in (0, 1, 2)] for i in range(0, n, 2)])
log()
log('Integrator check (centre crack, ds = 100 MPa, 2 -> 20 mm, stage B law): exact %.1f, numeric %.1f cycles, diff %.2e %%'
    % (exact, num, 100 * (num - exact) / exact))

# ---------------- 2. Lives for each toughness, FE K vs ASTM K ----------------
K_FE, K_ASTM = ci.KSolution('.'), ci.KSolution('.', 'ASTM')
dk0 = K_FE(A0, DP)
log('dK at the start = %.1f N/mm^1.5 (%.2f MPa*sqrt(m)) -> stage %s; da/dN = %.3e mm/cycle'
    % (dk0, dk0 / ci.ROOT1000, 'A' if dk0 < p['dK_T'] else 'B', ci.dadn(dk0)))
a_switch = None
for i in range(1, 30001):
    a = A0 + i * 0.001
    if K_FE(a, DP) >= p['dK_T']:
        a_switch = a; break
log('Stage A -> B when the crack reaches a = %.2f mm (a/W = %.3f)' % (a_switch, a_switch / ci.W))
log()
log('Life from a/W = 0.1 to the critical crack (critical crack from L1 at P_max, lower limit load C = 1.155)')
rows = []
for km in ci.KMAT_MPA_SQRT_M:
    for src, Ks in (('FE', K_FE), ('ASTM', K_ASTM)):
        ac, mode = ci.crit_a(ci.kmat_nmm(km), ci.LIMIT_C[ci.C_MAIN], Ks, P_MAX)
        N1 = life(Ks, ac, 0.02); N2 = life(Ks, ac, 0.01); N3 = life(Ks, ac, 0.005)
        rows.append((km, src, ac, N3))
        log('  Kmat %3g, K %-4s: a_crit %.2f mm, life %10.0f cycles  (step 0.02/0.01/0.005 mm: %.0f / %.0f / %.0f)'
            % (km, src, ac, N3, N1, N2, N3))
log()
for km in ci.KMAT_MPA_SQRT_M:
    nfe = [r[3] for r in rows if r[0] == km and r[1] == 'FE'][0]
    nas = [r[3] for r in rows if r[0] == km and r[1] == 'ASTM'][0]
    log('  Kmat %3g: ASTM-K life is %.1f %% of FE-K life (%+.1f %%)' % (km, 100 * nas / nfe, 100 * (nas - nfe) / nfe))
# growth to the same final crack (removes the small change in a_crit)
nfe = life(K_FE, 0.6 * ci.W, 0.005); nas = life(K_ASTM, 0.6 * ci.W, 0.005)
log('  Same crack range 0.1 -> 0.6 W: FE %.0f, ASTM %.0f cycles -> ASTM %+.1f %%' % (nfe, nas, 100 * (nas - nfe) / nfe))
nfe2 = life(K_FE, 0.2 * ci.W, 0.002); nas2 = life(K_ASTM, 0.2 * ci.W, 0.002)
log('  Short-crack part 0.1 -> 0.2 W: FE %.0f, ASTM %.0f cycles -> ASTM %+.1f %%' % (nfe2, nas2, 100 * (nas2 - nfe2) / nfe2))
log('  Fraction of the life spent growing from 0.1 W to 0.2 W (FE, Kmat 100): %.0f %%'
    % (100 * nfe2 / [r[3] for r in rows if r[0] == 100 and r[1] == 'FE'][0]))

with open(os.path.join(OUT, 'growth_lives.csv'), 'w') as fh:
    fh.write('Kmat_MPa_sqrt_m,K_source,a_crit_mm,life_cycles\n')
    for r in rows:
        fh.write('%g,%s,%.3f,%.0f\n' % r)
with open(os.path.join(OUT, 'growth_curve.csv'), 'w') as fh:
    fh.write('a_mm,a_over_W,N_FE,N_ASTM,dK_FE_Nmm15,dadN_FE_mm_per_cycle\n')
    _, hf = life(K_FE, 0.7 * ci.W, 0.01, record=True)
    _, ha = life(K_ASTM, 0.7 * ci.W, 0.01, record=True)
    for (a, nf), (_, na) in zip(hf, ha):
        dk = K_FE(min(a, 0.7 * ci.W), DP)
        fh.write('%.3f,%.4f,%.0f,%.0f,%.2f,%.4e\n' % (a, a / ci.W, nf, na, dk, ci.dadn(dk)))
open(os.path.join(OUT, 'growth_summary.txt'), 'w').write('\n'.join(lines) + '\n')
