"""L1: Is the crack safe?  BS 7910 / R6 Option 1 failure assessment diagram (FAD) for the Case 04 SENB specimen,
using the FE stress intensity factors.  Python 3 only (no Abaqus).
Usage: python crack_fad.py            -> results_fad_growth/fad_*.csv and fad_summary.txt"""
import math, os
import crack_inputs as ci

OUT = 'results_fad_growth'
os.makedirs(OUT, exist_ok=True)
P_ASSESS = 20000.0                 # assessment load (N), = the maximum load of the fatigue cycle in L2
K = ci.KSolution('.')
lines = []


def log(s=''):
    print(s); lines.append(s)


# ---------------- 1. Checks of the failure line ----------------
log('L1  BS 7910 / R6 Option 1 failure assessment, SENB W = %g, B = %g, S = %g mm' % (ci.W, ci.B, ci.S))
log('Material S355 (EN 10025-2 minimum, 16 < t <= 40 mm): yield %g MPa, tensile %g MPa, E = %g MPa'
    % (ci.SIG_Y, ci.SIG_U, ci.E))
log('mu = min(0.001E/sy, 0.6) = min(%.4f, 0.6) = %.4f' % (0.001 * ci.E / ci.SIG_Y, ci.MU))
log('N  = 0.3(1 - sy/su) = %.5f' % ci.N_EXP)
log('Lr,max = (sy + su)/(2 sy) = %.4f' % ci.LR_MAX)
log('Check f(0) = %.6f (must be 1)' % ci.f_fad(0.0))
f1 = (1.5) ** -0.5 * (0.3 + 0.7 * math.exp(-ci.MU))
log('Check f(1) by hand = 1.5^-0.5 (0.3 + 0.7 e^-mu) = %.5f ; code = %.5f' % (f1, ci.f_fad(1.0)))
log('Check continuity just above Lr = 1: f(1.000001) = %.5f' % ci.f_fad(1.000001))
log('f just below Lr,max = %.4f ; at Lr,max = %.4f (cut-off)' % (ci.f_fad(ci.LR_MAX - 1e-9), ci.f_fad(ci.LR_MAX)))
fad_curve = [(i * ci.LR_MAX / 400.0, ci.f_fad(i * ci.LR_MAX / 400.0 - 1e-12)) for i in range(401)]
with open(os.path.join(OUT, 'fad_curve.csv'), 'w') as fh:
    fh.write('Lr,f_Lr\n')
    for lr, f in fad_curve:
        fh.write('%.5f,%.5f\n' % (lr, f))

# ---------------- 2. Limit load check ----------------
log()
log('Limit load P_L = C * sy * B * (W - a)^2 / S   (3-point bend, plane strain, von Mises)')
for name, C in ci.LIMIT_C.items():
    log('  %-24s a/W = 0.5: P_L = %.1f N' % (name, ci.limit_load(25.0, C)))
log('  hand check, C = 1.155: 1.1547 x 345 x 25 x 25^2 / 200 = %.1f N' % (1.1547005 * 345 * 25 * 625 / 200))

# ---------------- 3. Assessment points at P = 20 kN ----------------
log()
log('Assessment points at P = %.0f kN (K from FE; Lr with the lower limit load C = 1.155)' % (P_ASSESS / 1000))
hdr = 'a/W   a(mm)  K(MPa*sqrt(m))   Lr     f(Lr)   ' + '  '.join('Kr@%g' % k for k in ci.KMAT_MPA_SQRT_M)
log(hdr)
with open(os.path.join(OUT, 'fad_points.csv'), 'w') as fh:
    fh.write('a_over_W,a_mm,K_Nmm15,K_MPa_sqrt_m,Lr_C1155,Lr_C1456,f_Lr_C1155,' +
             ','.join('Kr_Kmat%g' % k for k in ci.KMAT_MPA_SQRT_M) + '\n')
    for i in range(7):
        x = 0.1 * (i + 1); a = x * ci.W
        k = K(a, P_ASSESS)
        lr = P_ASSESS / ci.limit_load(a)
        lr2 = P_ASSESS / ci.limit_load(a, ci.LIMIT_C['deep crack (C = 1.455)'])
        krs = [k / ci.kmat_nmm(km) for km in ci.KMAT_MPA_SQRT_M]
        flag = ['FAIL' if ci.fails(kr, lr) else 'ok' for kr in krs]
        log('%.1f  %5.1f  %10.2f      %6.3f  %6.3f   ' % (x, a, k / ci.ROOT1000, lr, ci.f_fad(lr)) +
            '  '.join('%.3f %-4s' % (kr, fl) for kr, fl in zip(krs, flag)))
        fh.write('%.2f,%.2f,%.2f,%.3f,%.4f,%.4f,%.4f,' % (x, a, k, k / ci.ROOT1000, lr, lr2, ci.f_fad(lr)) +
                 ','.join('%.4f' % kr for kr in krs) + '\n')

log()
log('Critical crack length at P = %.0f kN' % (P_ASSESS / 1000))
with open(os.path.join(OUT, 'fad_critical.csv'), 'w') as fh:
    fh.write('Kmat_MPa_sqrt_m,limit_load,K_source,a_crit_mm,a_crit_over_W,mode\n')
    for km in ci.KMAT_MPA_SQRT_M:
        for name, C in ci.LIMIT_C.items():
            for src in ('FE', 'ASTM'):
                Ks = K if src == 'FE' else ci.KSolution('.', 'ASTM')
                ac, mode = ci.crit_a(ci.kmat_nmm(km), C, Ks, P_ASSESS)
                log('  Kmat %3g, %-24s K %-4s: a_crit = %6.2f mm (a/W = %.4f)  %s'
                    % (km, name, src, ac, ac / ci.W, mode))
                fh.write('%g,%s,%s,%.3f,%.5f,%s\n' % (km, name, src, ac, ac / ci.W, mode))

open(os.path.join(OUT, 'fad_summary.txt'), 'w').write('\n'.join(lines) + '\n')
