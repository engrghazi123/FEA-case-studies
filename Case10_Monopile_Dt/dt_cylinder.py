# -*- coding: utf-8 -*-
"""
Case 10 - How the buckling strength of a MONOPILE-like steel tube in bending depends on D/t.
Why: a LinkedIn comment on the tower post (1 Dec 2026): design codes go up to about D/t = 120, practice uses about
130-150 for monopiles, and the IEA 15 MW monopile (D/t about 180-240) is far beyond that. This study shows what
happens to the strength, and to the effect of imperfections, when D/t grows.

MODEL (the script writes the input file itself, no CAE; runs with "abaqus python dt_cylinder.py"):
  - steel tube, mid-surface radius R = 5000 mm (D = 10 m, as the IEA 15 MW monopile), length L = 20 m (2 D),
    wall t = 2 R / (D/t) for D/t = 80, 120, 160, 200, 240;
  - S4R shells, mesh rule of the 8-MW benchmark (meridional 0.172 sqrt(R t), around 0.344 sqrt(R t));
  - both ends rigid (kinematic coupling to a centre point); bottom fixed; PURE BENDING moment at the top
    (Riks, large displacements, elastic - perfectly plastic steel);
  - steel S355 with the yield stress for the plate thickness (EN 10025-2): t <= 16: 355, <= 40: 345, <= 63: 335,
    <= 80: 325, <= 100: 315, <= 150: 295 MPa; E = 210 GPa, nu = 0.3;
  - imperfection: ONE axisymmetric WELD DEPRESSION (Rotter & Teng 1989, type A) at mid-length, depth from the
    EN 1993-1-6 tolerance rule used in Case 03 step 6 (straight gauge l_gx = 4 sqrt(R t) measures U0 * l_gx,
    U0 = 0.006 / 0.016 for quality classes A / C);  GMNA = perfect tube.
LOAD FACTOR: M / M_pl with M_pl = 4 R^2 t f_y (plastic moment of a thin tube).
HAND CHECK: EN 1993-1-6:2007 meridional buckling (Annex D), classes A / C (Q = 40 / 16), C_x = 1:
  sigma_cr = 0.605 E t / R;  dw_k = sqrt(R/t) t / Q;  alpha = 0.62 / (1 + 1.91 (dw_k/t)^1.44);
  lam = sqrt(f_y / sigma_cr), lam_0 = 0.2, beta = 0.6, eta = 1, lam_p = sqrt(alpha / (1 - beta));
  chi = 1 - beta ((lam - lam_0)/(lam_p - lam_0))^eta  (lam_0 < lam < lam_p),  alpha / lam^2 (lam >= lam_p);
  code moment  M_Rk = chi f_y pi R^2 t  (first yield of the extreme fibre with the buckling stress) -> M_Rk / M_pl.
  (The 2007 rules treat bending like uniform compression; they are known to be conservative for bending.)
RUNS: DT_RUNS = comma list of jobs (default all), e.g. DT080_A,DT120_A;  DT_CPUS (default 2), DT_PART (file tag).
Results: results_dt/ (dt_results.csv, run_log_<part>.txt, curve_<job>.csv).  UNITS: mm, N, MPa.
L9 CHECK (DT_LBA=1): linear buckling (*Buckle, 6 modes) of the 5 perfect tubes under the unit moment M_pl
  -> results_dt_LBA/dt_lba.csv (M_cr / M_pl, M_cr / M_cl with M_cl = 0.605 E t/R * pi R^2 t, slenderness sqrt(M_pl/M_cr)).
  (Rebuilt 2 Dec 2026: the first LBA version of this file was overwritten by an older copy; same model and output.)
S8 (2 Dec 2026, night): DT_LOAD=AXIAL -> the same tubes under AXIAL COMPRESSION instead of bending: load factor
  N / N_pl with N_pl = 2 pi R t f_y, code value N_Rk / N_pl = chi (EN 1993-1-6:2007, meridional compression, Annex D).
  Jobs get "_AX", results go to results_dt_axial/.  DT_RIKS = other Riks line (e.g. smaller arc length) and DT_INC = max
  increments, for re-runs of runs that stalled; jobs then get "_R".
FOLLOW-UP RUNS (2 Dec 2026), to test two limits written in the README:
  DT_L    = tube length in diameters (default 2 -> L = 20 m; 4 -> L = 40 m).  Jobs get "_L4", results go to results_dt_long/.
  DT_MESH = mesh factor (default 1; 1.5 -> elements 1.5 x smaller in both directions).  Jobs get "_M1p5",
            results go to results_dt_mesh/.  The weld depression stays at mid-length.
"""
from __future__ import print_function
import os, sys, math, time, subprocess

R = 5000.0
L_D = float(os.environ.get('DT_L', '2'))          # tube length in diameters
L = L_D * 2.0 * R
MESH = float(os.environ.get('DT_MESH', '1'))      # 1.5 -> elements 1.5 x smaller
LBA = os.environ.get('DT_LBA', '') == '1'
AXIAL = os.environ.get('DT_LOAD', 'BEND').strip().upper() == 'AXIAL'
RIKS_LINE = os.environ.get('DT_RIKS', '').strip() or '0.02, 1.0, 1e-08, 0.05, 1.5'
RIKS_SET = bool(os.environ.get('DT_RIKS', '').strip())
INC = int(os.environ.get('DT_INC', '250'))
E, NU = 210000.0, 0.3
C_MERID, C_CIRC = 0.172 / MESH, 0.344 / MESH
DT_LIST = [80, 120, 160, 200, 240]
KINDS = ['LBA'] if LBA else ['A', 'C', 'GMNA']     # LBA check, or weld depression class A, class C, perfect
U0 = {'A': 0.006, 'C': 0.016}
Q_EN = {'A': 40.0, 'C': 16.0}
ABQ = os.environ.get('ABQ_CMD', 'abaqus')
CPUS = int(os.environ.get('DT_CPUS', '2'))
PART = os.environ.get('DT_PART', '')
TAG = ('_' + PART) if PART else ''
SUFFIX = (('' if L_D == 2.0 else '_L%g' % L_D) + ('' if MESH == 1.0 else '_M' + ('%g' % MESH).replace('.', 'p'))
          + ('_AX' if AXIAL else '') + ('_R' if RIKS_SET else ''))
WORK = 'results_dt_LBA' if LBA else (('results_dt_axial' if AXIAL else 'results_dt') + ('' if L_D == 2.0 else '_long')
                                     + ('' if MESH == 1.0 else '_mesh'))
WORK = os.environ.get('DT_WORK', '') or WORK            # optional other results folder (e.g. to re-check the LBA)
DATACHECK = os.environ.get('DT_DATACHECK', '') == '1'   # laptop test: write the input files + datacheck only
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import calibrate_dent as cal

ALL_RUNS = ['DT%03d_%s' % (dt, k) for k in KINDS for dt in DT_LIST]
_sel = [x.strip() for x in os.environ.get('DT_RUNS', '').split(',') if x.strip()]
RUNS = [r + SUFFIX for r in ALL_RUNS if (r in _sel or not _sel)]


def log(msg):
    print(msg)
    sys.stdout.flush()
    with open('run_log%s.txt' % TAG, 'a') as f:
        f.write(msg + '\n')


def fy_of(t):
    for tmax, f in ((16, 355.0), (40, 345.0), (63, 335.0), (80, 325.0), (100, 315.0), (150, 295.0)):
        if t <= tmax + 1e-9:
            return f
    raise ValueError('t > 150 mm')


def en_chi(t, fy, q):
    scr = 0.605 * E * t / R
    dwk = math.sqrt(R / t) * t / Q_EN[q]
    alpha = 0.62 / (1.0 + 1.91 * (dwk / t) ** 1.44)
    lam = math.sqrt(fy / scr)
    lam0, beta = 0.2, 0.6
    lamp = math.sqrt(alpha / (1.0 - beta))
    if lam <= lam0:
        chi = 1.0
    elif lam < lamp:
        chi = 1.0 - beta * (lam - lam0) / (lamp - lam0)
    else:
        chi = alpha / lam ** 2
    return chi, alpha, lam, scr


def rt_unit(x, lam):
    a = math.pi * abs(x) / lam
    return math.exp(-a) * (math.cos(a) + math.sin(a))


def weld_depth(t, q):
    lam = math.pi * math.sqrt(R * t) / (3.0 * (1.0 - NU ** 2)) ** 0.25
    lg = 4.0 * math.sqrt(R * t)
    n = 2400
    prof = [(-3.0 * lg + 6.0 * lg * i / float(n), 0.0) for i in range(n + 1)]
    prof = [(x, -rt_unit(x, lam)) for x, _ in prof]
    gd, _ = cal.gauge_depth(prof, lg, step=6.0 * lg / n)
    return U0[q] * lg / gd, lam, lg, gd


def write_inp(job, dt, kind):
    t = 2.0 * R / dt
    fy = fy_of(t)
    srt = math.sqrt(R * t)
    nc = int(math.ceil(2.0 * math.pi * R / (C_CIRC * srt) / 4.0) * 4)
    nm = int(math.ceil(L / (C_MERID * srt) / 2.0) * 2)      # even -> a node ring exactly at mid-length
    d0, lam = 0.0, 1.0
    if kind in U0:
        d0, lam, lg, gd = weld_depth(t, kind)
    out = ['*Heading', '%s  tube R = %.0f mm, t = %.3f mm (D/t = %d), L = %.0f mm, f_y = %.0f MPa, %s'
           % (job, R, t, dt, L, fy, 'perfect' if kind == 'GMNA' else 'weld depression class %s, d0 = %.3f mm' % (kind, d0)),
           '*Preprint, echo=NO, model=NO, history=NO, contact=NO', '*Node']
    nid = lambda i, j: j * nc + (i % nc) + 1
    for j in range(nm + 1):
        y = L * j / nm
        w = -d0 * rt_unit(y - L / 2.0, lam) if d0 > 0.0 and abs(y - L / 2.0) < 8.0 * lam else 0.0
        rr = R + w
        for i in range(nc):
            th = 2.0 * math.pi * i / nc
            out.append('%d, %.6f, %.6f, %.6f' % (nid(i, j), rr * math.cos(th), y, rr * math.sin(th)))
    rpb, rpt = (nm + 1) * nc + 1, (nm + 1) * nc + 2
    out += ['%d, 0., 0., 0.' % rpb, '%d, 0., %.3f, 0.' % (rpt, L)]
    out.append('*Element, type=S4R, elset=TUBE')
    k = 0
    for j in range(nm):
        for i in range(nc):
            k += 1
            out.append('%d, %d, %d, %d, %d' % (k, nid(i, j), nid(i, j + 1), nid(i + 1, j + 1), nid(i + 1, j)))
    n_el = k

    def nset(name, ids):
        out.append('*Nset, nset=%s' % name)
        out.extend(', '.join(str(x) for x in ids[a:a + 8]) for a in range(0, len(ids), 8))
    nset('NBOT', [nid(i, 0) for i in range(nc)])
    nset('NTOP', [nid(i, nm) for i in range(nc)])
    nset('RPB', [rpb])
    nset('RPT', [rpt])
    out += ['*Surface, type=NODE, name=SB', 'NBOT', '*Surface, type=NODE, name=ST', 'NTOP',
            '*Coupling, constraint name=CB, ref node=RPB, surface=SB', '*Kinematic',
            '*Coupling, constraint name=CT, ref node=RPT, surface=ST', '*Kinematic',
            '*Material, name=STEEL', '*Elastic', '%g, %g' % (E, NU), '*Plastic', '%g, 0.' % fy,
            '*Shell Section, elset=TUBE, material=STEEL', '%.4f, 5' % t,
            '*Boundary', 'RPB, ENCASTRE']
    mpl = 4.0 * R * R * t * fy
    npl = 2.0 * math.pi * R * t * fy                  # squash load of the tube
    if kind == 'LBA':                     # L9 check: eigenvalues = M_cr / M_pl
        out += ['*Step, name=LBA, perturbation', '*Buckle, eigensolver=lanczos', '6, 0., , ',     # only positive eigenvalues (pure bending gives +/- pairs)
               
                '*Cload', 'RPT, 6, %.6e' % mpl, '*Output, field', '*Node Output', 'U', '*End Step']
    else:
        load = ['RPT, 2, %.6e' % (-npl)] if AXIAL else ['RPT, 6, %.6e' % mpl]     # axial: push the top end down
        hist = ['RF2', 'U2'] if AXIAL else ['RM3', 'UR3']
        out += ['*Step, name=RIKS, nlgeom=YES, inc=%d' % INC, '*Static, riks', RIKS_LINE,
                '*Cload'] + load + [
                '*Output, field, frequency=10', '*Node Output', 'U', '*Element Output', 'S, PEEQ',
                '*Output, history, frequency=1', '*Node Output, nset=RPB', hist[0], '*Node Output, nset=RPT', hist[1],
                '*End Step']
    with open(job + '.inp', 'w') as f:
        f.write('\n'.join(out) + '\n')
    return dict(t=t, fy=fy, nc=nc, nm=nm, n_el=n_el, d0=d0, mpl=mpl, npl=npl, ref=npl if AXIAL else mpl, lam=lam)


def finished(job):
    if not os.path.exists(job + '.odb') or os.path.exists(job + '.lck') or not os.path.exists(job + '.sta'):
        return False
    return True


def run(job):
    if finished(job):
        log('   (%s already finished - results reused)' % job)
        return 0.0
    t0 = time.time()
    subprocess.call('%s job=%s cpus=%d interactive ask_delete=OFF%s' % (ABQ, job, CPUS, ' datacheck' if DATACHECK else ''),
                    shell=True)
    return time.time() - t0


def history(job, mpl):
    from odbAccess import openOdb
    odb = openOdb(job + '.odb', readOnly=True)
    lpf, rot = [], []
    try:
        st = odb.steps['RIKS']
        for key in st.historyRegions.keys():
            hr = st.historyRegions[key]
            kf, kd = ('RF2', 'U2') if AXIAL else ('RM3', 'UR3')
            if kf in hr.historyOutputs.keys():
                lpf = [abs(d[1]) / mpl for d in hr.historyOutputs[kf].data]
            if kd in hr.historyOutputs.keys():
                rot = [d[1] for d in hr.historyOutputs[kd].data]
    finally:
        odb.close()
    with open('curve_%s.csv' % job, 'w') as f:
        f.write('increment,N_over_Npl,U2_top_mm\n' if AXIAL else 'increment,M_over_Mpl,UR3_top_rad\n')
        for i, v in enumerate(lpf):
            f.write('%d,%.5f,%s\n' % (i, v, ('%.6f' % rot[i]) if i < len(rot) else ''))
    return lpf, rot


def eigenvalues(job):
    import re
    from odbAccess import openOdb
    odb = openOdb(job + '.odb', readOnly=True)
    ev = []
    try:
        for fr in odb.steps['LBA'].frames:
            m = re.search(r'EigenValue\s*=\s*([-+0-9.Ee]+)', fr.description)
            if m:
                ev.append(float(m.group(1)))
    finally:
        odb.close()
    return ev


def main():
    if not os.path.exists(WORK):
        os.makedirs(WORK)
    os.chdir(WORK)
    log('=' * 100)
    log('Case 10 D/t study started %s, part "%s", %d cores, runs: %s'
        % (time.strftime('%Y-%m-%d %H:%M'), PART or 'all', CPUS, ', '.join(RUNS)))
    if L_D != 2.0 or MESH != 1.0:
        log('FOLLOW-UP: tube length L = %.0f mm (%g D), mesh factor %g' % (L, L_D, MESH))
    if AXIAL:
        log('LOAD: axial compression (load factor N / N_pl, N_pl = 2 pi R t f_y)')
    if RIKS_SET or INC != 250:
        log('RIKS: "%s", at most %d increments' % (RIKS_LINE, INC))
    csv = 'dt_lba.csv' if LBA else 'dt_results.csv'
    if LBA and not os.path.exists(csv):
        with open(csv, 'w') as f:
            f.write('job,D_over_t,t_mm,fy_MPa,Mcr_over_Mpl,Mcr_over_Mclassical,sigma_cl_MPa,slenderness_moment,'
                    'eigenvalues\n')
    if not os.path.exists(csv):
        with open(csv, 'w') as f:
            f.write('job,D_over_t,t_mm,fy_MPa,kind,d0_mm,elements,'
                    + ('N_max_over_Npl,EN2007_NRk_over_Npl,' if AXIAL else 'M_max_over_Mpl,EN2007_MRk_over_Mpl,') + 'chi_EN,'
                    'alpha_EN,lambda_EN,sigma_cr_MPa,increments,wall_s\n')
    for job in RUNS:
        dt = int(job[2:5]); kind = job.split('_')[1]
        g = write_inp(job, dt, kind)
        log('-- %s: D/t %d, t = %.2f mm, f_y = %.0f MPa, %d x %d = %d S4R, %s'
            % (job, dt, g['t'], g['fy'], g['nc'], g['nm'], g['n_el'],
               'perfect' if kind == 'GMNA' else 'weld depression d0 = %.2f mm (class %s)' % (g['d0'], kind)))
        if DATACHECK:
            job_dc = job + '_DC'
            os.rename(job + '.inp', job_dc + '.inp') if not os.path.exists(job_dc + '.inp') else None
            run(job_dc)
            txt = open(job_dc + '.dat').read() if os.path.exists(job_dc + '.dat') else ''
            n_err = txt.upper().count('***ERROR')
            log('   datacheck: %s (%d error(s) in %s.dat)' % ('OK' if n_err == 0 and txt else 'PROBLEM', n_err, job_dc))
            continue
        wall = run(job)
        if not os.path.exists(job + '.odb'):
            log('   FAILED (no result file) - see %s.msg' % job)
            continue
        if kind == 'LBA':
            try:
                ev = eigenvalues(job)
            except Exception as exc:
                log('   could not read %s: %s' % (job, exc))
                continue
            scl = 0.605 * E * g['t'] / R
            mcl = scl * math.pi * R * R * g['t']
            lam1 = ev[0] if ev else float('nan')
            log('   M_cr / M_pl = %.5f, M_cr / M_cl = %.5f (classical %.1f MPa), slenderness sqrt(M_pl/M_cr) = %.4f'
                % (lam1, lam1 * g['mpl'] / mcl, scl, math.sqrt(1.0 / lam1)))
            with open(csv, 'a') as f:
                f.write('%s,%d,%.3f,%.0f,%.5f,%.5f,%.1f,%.4f,%s\n'
                        % (job, dt, g['t'], g['fy'], lam1, lam1 * g['mpl'] / mcl, scl, math.sqrt(1.0 / lam1),
                           ' '.join('%.5f' % v for v in ev)))
            continue
        try:
            lpf, rot = history(job, g['ref'])
        except Exception as exc:
            log('   could not read %s: %s' % (job, exc))
            continue
        q = kind if kind in Q_EN else 'A'
        chi, alpha, lam, scr = en_chi(g['t'], g['fy'], q)
        en = chi if AXIAL else chi * math.pi / 4.0    # axial: N_Rk/N_pl = chi; bending: chi f_y pi R^2 t / (4 R^2 t f_y)
        mmax = max(lpf) if lpf else float('nan')
        log('   %s = %.4f (%d increments, %.0f s);  EN 1993-1-6:2007 class %s: chi = %.3f -> %s = %.3f'
            % ('N_max / N_pl' if AXIAL else 'M_max / M_pl', mmax, len(lpf) - 1, wall, q, chi,
               'N_Rk / N_pl' if AXIAL else 'M_Rk / M_pl', en))
        with open(csv, 'a') as f:
            f.write('%s,%d,%.3f,%.0f,%s,%.3f,%d,%.4f,%.4f,%.4f,%.4f,%.4f,%.1f,%d,%.0f\n'
                    % (job, dt, g['t'], g['fy'], kind, g['d0'], g['n_el'], mmax, en, chi, alpha, lam, scr,
                       len(lpf) - 1, wall))
    log('Finished %s' % time.strftime('%Y-%m-%d %H:%M'))


if __name__ == '__main__':
    main()
