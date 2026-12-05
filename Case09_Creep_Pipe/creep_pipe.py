# -*- coding: utf-8 -*-
"""
Case 09 - CREEP of a thick-walled pipe under internal pressure (P91 steel, 650 C), checked against the closed-form
steady-state solution for Norton creep.

PIPE (published geometry, Zhao, Gong, Wang & Li, High Temp. Mater. Proc. 35(5) 2016 441-447):
    outer diameter 355.6 mm, wall 63.5 mm  ->  a = 114.3 mm, b = 177.8 mm;  internal pressure p = 16.55 MPa; closed ends.
MATERIAL (P91, 650 C, Hyde et al. 2014, IntechOpen, DOI 10.5772/57052, Table 2; sigma in MPa, t in hours):
    Norton creep   eps_dot = A sigma^n ,  A = 1.09e-20,  n = 8.462     (the 'no damage' part of their model)
    Elastic: E = 167500 MPa (P91 at 600 C, Materials at High Temperatures 2023; at 650 C it is a little lower -
             E only changes HOW FAST the stresses move, not the final steady state), nu = 0.3.
WHAT-IF RUNS: n = 1, 3, 5 with A chosen so that the creep rate at SIG0 = 30 MPa is the same as for P91
    (A_n = A * SIG0^(8.462 - n)).  n = 1 must give the elastic (Lame) stresses at all times.
CLOSED FORM (steady state, Norton, closed-end thick cylinder), x = (b/r)^(2/n), D = (b/a)^(2/n) - 1:
    s_r = -p (x - 1)/D,   s_th = p ((2/n - 1) x + 1)/D,   s_z = (s_r + s_th)/2
MODEL: axisymmetric strip of the wall (CAX8R), N_THROUGH elements through the wall, 2 high; inner face pressure p;
    bottom fixed axially; top face loaded with the closed-end tension and kept flat (*EQUATION on U2).
STEPS: 1 elastic (*STATIC), 2 creep (*VISCO) for T_END hours; stresses saved at fixed times (0.1 h ... T_END).
RESULTS: results_creep/creep_paths.csv (stress through the wall at every saved time), creep_results.csv, summary.txt
RUN on the server with run_creep_ALL.bat (2 parts x 1 core + the watcher). UNITS: mm, N, MPa, hours.
"""
from __future__ import print_function
import os, sys, math, time, subprocess

A_IN, B_OUT, P = 114.3, 177.8, 16.55
E, NU = 167500.0, 0.3
A_P91, N_P91 = 1.09e-20, 8.462
SIG0 = 30.0
T_END = 100000.0
TIMES = [0.1, 1, 3, 10, 30, 100, 300, 1000, 3000, 10000, 30000, 100000]
CETOL = 1.0e-5
ABQ = os.environ.get('ABQ_CMD', 'abaqus')
CPUS = int(os.environ.get('CREEP_CPUS', '1'))
WORK = 'results_creep'
PART = os.environ.get('CREEP_PART', '')           # file-name tag, so two parallel parts never write the same file
TAG = ('_' + PART) if PART else ''
LOGFILE = os.path.join(WORK, 'run_log.txt')
# (job, n, elements through the wall)
RUNS = [('CREEP_n1', 1.0, 20), ('CREEP_n3', 3.0, 20), ('CREEP_n5', 5.0, 20),
        ('CREEP_P91', N_P91, 20), ('CREEP_P91_fine', N_P91, 40)]
_sel = [x.strip() for x in os.environ.get('CREEP_RUNS', '').split(',') if x.strip()]
if _sel:
    RUNS = [r for r in RUNS if r[0] in _sel]


def log(msg):
    print(msg)
    sys.stdout.flush()
    with open(LOGFILE, 'a') as f:
        f.write(msg + '\n')


def a_coeff(n):
    return A_P91 * SIG0 ** (N_P91 - n)


def closed_form(r, n):
    a, b, p = A_IN, B_OUT, P
    D = (b / a) ** (2.0 / n) - 1.0
    x = (b / r) ** (2.0 / n)
    sr = -p * (x - 1.0) / D
    sth = p * ((2.0 / n - 1.0) * x + 1.0) / D
    return sr, (sr + sth) / 2.0, sth


def lame(r):
    a, b, p = A_IN, B_OUT, P
    K = p * a * a / (b * b - a * a)
    return K * (1 - b * b / (r * r)), K, K * (1 + b * b / (r * r))


def mises(s1, s2, s3):
    return math.sqrt(0.5 * ((s1 - s2) ** 2 + (s2 - s3) ** 2 + (s3 - s1) ** 2))


def write_inp(job, n, ne):
    a, b = A_IN, B_OUT
    t = b - a
    h = t / 2.0
    nz = 2
    nr_n, nz_n = 2 * ne + 1, 2 * nz + 1
    nid = lambda i, j: j * nr_n + i + 1
    used, els = set(), []
    for j in range(nz):
        for i in range(ne):
            i0, j0 = 2 * i, 2 * j
            c = [nid(i0, j0), nid(i0 + 2, j0), nid(i0 + 2, j0 + 2), nid(i0, j0 + 2),
                 nid(i0 + 1, j0), nid(i0 + 2, j0 + 1), nid(i0 + 1, j0 + 2), nid(i0, j0 + 1)]
            els.append(c)
            used.update(c)
    out = ['*Heading', '%s  creep of a thick pipe, n = %g, %d elements through the wall' % (job, n, ne),
           '*Preprint, echo=NO, model=NO, history=NO, contact=NO', '*Node']
    for j in range(nz_n):
        for i in range(nr_n):
            if nid(i, j) in used:
                out.append('%d, %.8f, %.8f' % (nid(i, j), a + t * i / (nr_n - 1), h * j / (nz_n - 1)))
    out.append('*Element, type=CAX8R, elset=WALL')
    for k, c in enumerate(els):
        out.append('%d, ' % (k + 1) + ', '.join(str(x) for x in c))
    inner = [k + 1 for k in range(len(els)) if k % ne == 0]
    top = [k + 1 for k in range(len(els)) if k // ne == nz - 1]
    top_nodes = [nid(i, nz_n - 1) for i in range(nr_n)]
    out.append('*Elset, elset=INNER')                     # at most 16 items per data line (Abaqus rule)
    out += [', '.join(str(x) for x in inner[k:k + 8]) for k in range(0, len(inner), 8)]
    out.append('*Elset, elset=TOPE')
    out += [', '.join(str(x) for x in top[k:k + 8]) for k in range(0, len(top), 8)]
    out += ['*Nset, nset=BOTTOM, generate', '%d, %d, 1' % (nid(0, 0), nid(nr_n - 1, 0))]
    out += ['*Material, name=P91', '*Elastic', '%g, %g' % (E, NU), '*Creep, law=TIME', '%.6e, %.6f, 0.' % (a_coeff(n), n)]
    out += ['*Solid Section, elset=WALL, material=P91']
    out += ['*Boundary', 'BOTTOM, 2, 2']
    out += ['*Equation']                                   # top stays flat: U2(node) = U2(first top node)
    for nd in top_nodes[1:]:
        out += ['2', '%d, 2, 1., %d, 2, -1.' % (nd, top_nodes[0])]
    out += ['*Time Points, name=TP']
    for k in range(0, len(TIMES), 8):                     # at most 8 values per line
        out.append(', '.join('%g' % x for x in TIMES[k:k + 8]))
    K = P * a * a / (b * b - a * a)
    out += ['*Step, name=ELASTIC', '*Static', '1., 1.', '*Dload', 'INNER, P4, %.8f' % P, 'TOPE, P3, %.8f' % (-K),
            '*Output, field', '*Element Output, position=NODES', 'S, CEEQ', '*End Step']
    out += ['*Step, name=CREEP, inc=100000', '*Visco, cetol=%g' % CETOL, '0.01, %g, 1e-08, %g' % (T_END, T_END / 10.0),
            '*Output, field, time points=TP', '*Element Output, position=NODES', 'S, CEEQ', '*End Step']
    with open(job + '.inp', 'w') as fh:
        fh.write('\n'.join(out) + '\n')
    return h


def finished(job):
    if not os.path.exists(job + '.odb') or os.path.exists(job + '.lck'):
        return False
    for ext in ('.sta', '.msg'):
        if os.path.exists(job + ext):
            txt = open(job + ext).read().upper()
            if 'COMPLETED' in txt and 'NOT BEEN COMPLETED' not in txt and 'NOT COMPLETED' not in txt:
                return True
    return False


def run(job):
    if finished(job):
        log('   (%s already finished - results reused)' % job)
        return True, 0.0
    t0 = time.time()
    subprocess.call('%s job=%s cpus=%d interactive ask_delete=OFF' % (ABQ, job, CPUS), shell=True)
    return finished(job), time.time() - t0


def read_paths(job, h):
    """Averaged nodal stresses on the mid-height line, for every saved time. Returns [(time_h, [(r, sr, sz, sth, ceeq)])]."""
    from odbAccess import openOdb
    from abaqusConstants import ELEMENT_NODAL
    odb = openOdb(job + '.odb', readOnly=True)
    out = []
    try:
        insts = odb.rootAssembly.instances
        inst = [insts[k] for k in insts.keys() if len(insts[k].nodes) > 0][0]
        xyz = dict((nd.label, nd.coordinates) for nd in inst.nodes)
        mid = set(k for k, c in xyz.items() if abs(c[1] - h / 2.0) < 1e-6 * h)
        for sname, t0 in (('ELASTIC', 0.0), ('CREEP', 0.0)):
            for fr in odb.steps[sname].frames:
                if sname == 'ELASTIC' and fr.frameValue < 0.999:
                    continue
                if sname == 'CREEP' and fr.frameValue <= 0.0:
                    continue
                acc = {}
                ceeq = {}
                for v in fr.fieldOutputs['S'].getSubset(position=ELEMENT_NODAL).values:
                    if v.nodeLabel not in mid:
                        continue
                    s = acc.setdefault(v.nodeLabel, [0.0, 0.0, 0.0, 0])
                    s[0] += v.data[0]; s[1] += v.data[1]; s[2] += v.data[2]; s[3] += 1
                if 'CEEQ' in fr.fieldOutputs.keys():
                    for v in fr.fieldOutputs['CEEQ'].getSubset(position=ELEMENT_NODAL).values:
                        if v.nodeLabel in mid:
                            c = ceeq.setdefault(v.nodeLabel, [0.0, 0])
                            c[0] += v.data; c[1] += 1
                pts = sorted([(xyz[k][0], s[0] / s[3], s[1] / s[3], s[2] / s[3],
                               (ceeq[k][0] / ceeq[k][1]) if k in ceeq else 0.0) for k, s in acc.items()])
                out.append((0.0 if sname == 'ELASTIC' else fr.frameValue, pts))
    finally:
        odb.close()
    return out


def main():
    if not os.path.exists(WORK):
        os.makedirs(WORK)
    os.chdir(WORK)
    global LOGFILE
    LOGFILE = 'run_log%s.txt' % TAG
    log('=' * 100)
    log('Case 09 creep pipe started %s  a = %g, b = %g, p = %g MPa, P91 A = %g n = %g, T_END = %g h'
        % (time.strftime('%Y-%m-%d %H:%M'), A_IN, B_OUT, P, A_P91, N_P91, T_END))
    if not os.path.exists('creep_results%s.csv' % TAG):
        with open('creep_results%s.csv' % TAG, 'w') as f:
            f.write('job,n,A,n_through,time_end_h,max_err_hoop_pct_of_pa_t,max_err_radial_pct_of_pa_t,'
                    'max_err_axial_pct_of_pa_t,hoop_in_FE,hoop_in_exact,hoop_out_FE,hoop_out_exact,'
                    'mises_max_FE,ceeq_in_end,ceeq_out_end,wall_s,status\n')
    if not os.path.exists('creep_paths%s.csv' % TAG):
        with open('creep_paths%s.csv' % TAG, 'w') as f:
            f.write('job,n,time_h,r_mm,s_r,s_z,s_th,mises,ceeq,s_r_ss,s_z_ss,s_th_ss\n')
    ref = P * A_IN / (B_OUT - A_IN)          # p a / t, used to express the errors
    for job, n, ne in RUNS:
        h = write_inp(job, n, ne)
        log('-- %s: n = %g, A = %.4e, %d elements through the wall' % (job, n, a_coeff(n), ne))
        ok, wall = run(job)
        if not ok:
            log('   FAILED (see %s.msg / %s.sta)' % (job, job))
            with open('creep_results%s.csv' % TAG, 'a') as f:
                f.write('%s,%g,%.4e,%d' % (job, n, a_coeff(n), ne) + ',' * 11 + '%.0f,FAILED\n' % wall)
            continue
        frames = read_paths(job, h)
        with open('creep_paths%s.csv' % TAG, 'a') as f:
            for tt, pts in frames:
                for (r, sr, sz, sth, ce) in pts:
                    c = closed_form(r, n)
                    f.write('%s,%g,%g,%.4f,%.4f,%.4f,%.4f,%.4f,%.6e,%.4f,%.4f,%.4f\n'
                            % (job, n, tt, r, sr, sz, sth, mises(sr, sz, sth), ce, c[0], c[1], c[2]))
        tt, pts = frames[-1]
        eh = max(abs(p_[3] - closed_form(p_[0], n)[2]) for p_ in pts) / ref * 100
        er = max(abs(p_[1] - closed_form(p_[0], n)[0]) for p_ in pts) / ref * 100
        ez = max(abs(p_[2] - closed_form(p_[0], n)[1]) for p_ in pts) / ref * 100
        mm = max(mises(p_[1], p_[2], p_[3]) for p_ in pts)
        log('   end time %.0f h: hoop inner %.3f (exact %.3f), outer %.3f (exact %.3f) MPa; largest error hoop %.2f %%, '
            'radial %.2f %%, axial %.2f %% of p a/t; creep strain inner %.2e, outer %.2e; %.0f s'
            % (tt, pts[0][3], closed_form(A_IN, n)[2], pts[-1][3], closed_form(B_OUT, n)[2], eh, er, ez,
               pts[0][4], pts[-1][4], wall))
        with open('creep_results%s.csv' % TAG, 'a') as f:
            f.write('%s,%g,%.4e,%d,%.1f,%.3f,%.3f,%.3f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4e,%.4e,%.0f,OK\n'
                    % (job, n, a_coeff(n), ne, tt, eh, er, ez, pts[0][3], closed_form(A_IN, n)[2], pts[-1][3],
                       closed_form(B_OUT, n)[2], mm, pts[0][4], pts[-1][4], wall))
    log('Finished %s' % time.strftime('%Y-%m-%d %H:%M'))


main()
