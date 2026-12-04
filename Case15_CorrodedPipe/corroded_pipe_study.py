# -*- coding: utf-8 -*-
"""
Case 15 - BURST PRESSURE of a pipe with a CORROSION PATCH: Abaqus (elastic-plastic, large deformation) compared with
the DNV-RP-F101 capacity equation for a single longitudinal corrosion defect under internal pressure (Part B).

WHAT THE SCRIPT DOES (run with:  abaqus python corroded_pipe_study.py   - no Abaqus/CAE needed)
  1. Writes the Abaqus input file of a QUARTER model of a steel pipe with a rectangular, flat-bottomed corrosion patch
     on the outside: depth d, length L (along the pipe), width w (around the pipe). Two symmetry planes: the plane
     through the pipe axis and the patch centre, and the plane across the pipe through the patch centre.
     Mesh made by the script: 20-node bricks (C3D20R), small elements in and around the patch.
  2. Loads: internal pressure on the inner surface + the axial end-cap pull of a closed pipe. Arc-length method (Riks)
     with large deformation (nlgeom): the pressure goes up until the pipe wall cannot carry more -> the peak pressure
     is the burst (plastic collapse) pressure of the model.
  3. Steel API 5L X65: SMYS 448 MPa, SMTS 531 MPa; true stress-strain curve: power law that passes through the yield
     stress and through the true tensile strength at the uniform strain (Considere condition), my pick: e_u = 8 %.
  4. DNV-RP-F101 (single defect, longitudinal pressure loading, capacity equation without safety factors):
        P_f = 2 t f_u / (D - t) * (1 - d/t) / (1 - (d/t) / Q),   Q = sqrt(1 + 0.31 (L / sqrt(D t))^2)
     and for the pipe without corrosion P_f = 2 t f_u / (D - t).
  5. Writes results_burst/burst_results.csv and results_burst/run_log.txt.

UNITS: mm, N, MPa.
"""
from __future__ import print_function
import os
import math
import subprocess
import time

# =====================================================================
# SETTINGS
# =====================================================================
D = 508.0             # outer diameter, mm (20 inch)
T = 12.7              # wall thickness, mm (D/t = 40)
W_PATCH = 100.0       # patch width around the pipe (outer surface), mm
F_Y, F_U, E_U = 448.0, 531.0, 0.08     # X65: SMYS, SMTS, engineering uniform strain (my pick)
E_MOD, NU = 207000.0, 0.3
P_REF = 10.0          # reference pressure for Riks, MPa (pressure = LPF x P_REF)
# runs: (name, d/t, L mm); d/t = 0 is the pipe without corrosion
RUNS = [('INTACT', 0.0, 0.0),
        ('D50_L100', 0.5, 100.0), ('D50_L200', 0.5, 200.0), ('D50_L400', 0.5, 400.0), ('D50_L800', 0.5, 800.0),
        ('D25_L200', 0.25, 200.0), ('D75_L200', 0.75, 200.0)]
MESH = dict(n_lig=4, n_dep=2, n_tw=8, n_tr=18, n_zl=10, n_zr=12)   # element numbers (see write_input)
MESH_FINE = dict(n_lig=6, n_dep=3, n_tw=12, n_tr=26, n_zl=16, n_zr=18)
MESH_CHECK = [('D50_L200_FINE', 0.5, 200.0)]
WORK_DIR = os.environ.get('BP_WORK', 'results_burst')
NUM_CPUS = int(os.environ.get('BP_CPUS', '4'))
ONLY = os.environ.get('BP_ONLY', '').strip()
ABQ = os.environ.get('ABQ_CMD', 'abaqus')
# =====================================================================
R_O = 0.5 * D
R_I = R_O - T


def log(msg):
    print(msg)
    with open('run_log.txt', 'a') as f:
        f.write(msg + '\n')


def dnv_f101(dt, L):
    p0 = 2.0 * T * F_U / (D - T)
    if dt <= 0.0:
        return p0
    q = math.sqrt(1.0 + 0.31 * (L / math.sqrt(D * T)) ** 2)
    return p0 * (1.0 - dt) / (1.0 - dt / q)


def true_curve():
    """Power law sigma = s0 (1 + ep/e0)^n through the yield stress (true) and the true tensile strength at the true
    uniform plastic strain, with d(sigma)/d(ep) = sigma there (Considere: necking starts at the tensile strength)."""
    s0 = F_Y * (1.0 + F_Y / E_MOD)
    su = F_U * (1.0 + E_U)
    epu = math.log(1.0 + E_U) - su / E_MOD
    lo, hi = 1e-5, 0.5                       # Considere: n = e0 + epu; solve s0 (1 + epu/e0)^(e0 + epu) = su
    for _ in range(200):
        e0 = 0.5 * (lo + hi)
        v = s0 * (1.0 + epu / e0) ** (e0 + epu)
        if v > su:
            lo = e0
        else:
            hi = e0
    n = e0 + epu
    pts = [0.0, 0.002, 0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.15, 0.2, 0.3, 0.5, 0.75, 1.0]
    return [(s0 * (1.0 + ep / e0) ** n, ep) for ep in pts], (s0, su, epu, n, e0)


def graded(n, total, h_first):
    """n lengths, the first h_first, growing geometrically, sum = total (h_first >= total/n gives equal lengths)."""
    if h_first * n >= total:
        return [total / n] * n
    lo, hi = 1.0, 5.0
    for _ in range(200):
        r = 0.5 * (lo + hi)
        if h_first * (r ** n - 1.0) / (r - 1.0) > total:
            hi = r
        else:
            lo = r
    seg = [h_first * r ** i for i in range(n)]
    k = total / sum(seg)
    return [v * k for v in seg]


def both_sides(n_in, n_out, edge, total, h_edge):
    """Grid from 0 to total with a fine region around 'edge': n_in elements on [0, edge] (fine near edge),
    n_out on [edge, total] (fine near edge)."""
    inner = list(reversed(graded(n_in, edge, h_edge)))
    outer = graded(n_out, total - edge, h_edge)
    pts, x = [0.0], 0.0
    for s in inner + outer:
        x += s
        pts.append(x)
    return pts


def halfpts(pts):
    out = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        out += [0.5 * (a + b), b]
    return out


def write_input(name, dt, L, mesh, inc=60, arc_max=0.2):
    m = mesh
    intact = dt <= 0.0
    d = dt * T
    th_w = 0.5 * W_PATCH / R_O                       # patch half-width as an angle
    lz = 0.5 * L if not intact else 100.0           # patch half-length (intact: just a grid split)
    zmax = lz + 1.5 * D                              # modelled half-length of the pipe
    hz = min(0.15 * lz, 10.0) if not intact else 20.0
    # through the wall: ligament (r_i .. r_o - d), then the patch depth (r_o - d .. r_o)
    if intact:
        rr = [R_I + T * k / (m['n_lig'] + m['n_dep']) for k in range(m['n_lig'] + m['n_dep'] + 1)]
    else:
        rr = [R_I + (T - d) * k / m['n_lig'] for k in range(m['n_lig'] + 1)]
        rr += [R_O - d + d * k / m['n_dep'] for k in range(1, m['n_dep'] + 1)]
    th = both_sides(m['n_tw'], m['n_tr'], th_w, math.pi, 0.15 * th_w)
    zz = both_sides(m['n_zl'], m['n_zr'], lz, zmax, hz)
    R, TH, Z = halfpts(rr), halfpts(th), halfpts(zz)
    nr, nt, nz = len(R), len(TH), len(Z)
    i_dep = 2 * m['n_lig']                          # half-grid index of r = r_o - d
    j_w = 2 * m['n_tw']                             # index of theta = patch edge
    k_l = 2 * m['n_zl']                             # index of z = patch end
    # elements: local axes (xi, eta, zeta) = (theta, z, r); offsets in half-grid units
    corner = [(0, 0, 0), (2, 0, 0), (2, 2, 0), (0, 2, 0), (0, 0, 2), (2, 0, 2), (2, 2, 2), (0, 2, 2)]
    mid = [(1, 0, 0), (2, 1, 0), (1, 2, 0), (0, 1, 0), (1, 0, 2), (2, 1, 2), (1, 2, 2), (0, 1, 2),
           (0, 0, 1), (2, 0, 1), (2, 2, 1), (0, 2, 1)]
    nid, nodes, elems, inner, ends = {}, [], [], [], []

    def node(i, j, k):
        key = (i, j, k)
        if key not in nid:
            nid[key] = len(nodes) + 1
            r, t, z = R[i], TH[j], Z[k]
            nodes.append((nid[key], r * math.cos(t), r * math.sin(t), z))
        return nid[key]
    for i in range(0, nr - 1, 2):
        for j in range(0, nt - 1, 2):
            for k in range(0, nz - 1, 2):
                if (not intact) and i >= i_dep and j < j_w and k < k_l:
                    continue                          # removed by corrosion
                ids = [node(i + di, j + dj, k + dk) for (dj, dk, di) in corner + mid]
                eid = len(elems) + 1
                elems.append((eid, ids))
                if i == 0:
                    inner.append(eid)
                if k + 2 == nz - 1:
                    ends.append(eid)
    ysym = sorted(set(v for (i, j, k), v in nid.items() if j == 0 or j == nt - 1))
    zsym = sorted(set(v for (i, j, k), v in nid.items() if k == 0))
    xfix = [nid[(0, nt - 1, nz - 1)]]
    # monitor node: inner surface under the patch centre
    mon = nid[(0, 0, 0)]
    curve, _ = true_curve()
    s_ax = R_I ** 2 / (R_O ** 2 - R_I ** 2)          # axial end-cap stress per unit pressure
    L_ = ['*Heading', '%s: quarter pipe D %.0f x t %.1f, patch d/t %.2f, L %.0f, w %.0f mm (Case 15)'
          % (name, D, T, dt, L, W_PATCH), '*Node']
    L_ += ['%d, %.6f, %.6f, %.6f' % n for n in nodes]
    L_.append('*Element, type=C3D20R, elset=ALL')
    for eid, ids in elems:
        L_.append('%d, %s,' % (eid, ', '.join(str(v) for v in ids[:15])))
        L_.append(', '.join(str(v) for v in ids[15:]))

    def nset(nm, ids, kw='Nset, nset'):
        out = ['*%s=%s' % (kw, nm)]
        for q in range(0, len(ids), 12):
            out.append(', '.join(str(v) for v in ids[q:q + 12]))
        return out
    L_ += nset('YSYM', ysym) + nset('ZSYM', zsym) + nset('XFIX', xfix) + nset('MON', [mon])
    L_ += nset('INNER', inner, 'Elset, elset') + nset('ENDS', ends, 'Elset, elset')
    L_ += ['*Material, name=X65', '*Elastic', '%g, %g' % (E_MOD, NU), '*Plastic']
    L_ += ['%.3f, %.5f' % (s, e) for s, e in curve]
    L_ += ['*Solid Section, elset=ALL, material=X65',
           '*Boundary', 'YSYM, 2, 2', 'ZSYM, 3, 3', 'XFIX, 1, 1',
           '*Step, name=Burst, nlgeom=YES, inc=%d' % inc,
           '*Static, riks',
           # initial arc, total arc, min arc, max arc, max LPF
           '0.1, 1.0, 1e-06, %g, 5.0' % arc_max,
           '*Dload',
           'INNER, P1, %g' % P_REF,
           'ENDS, P5, %g' % (-P_REF * s_ax),
           '*Output, field, frequency=5', '*Node Output', 'U,', '*Element Output', 'S, PEEQ',
           '*Output, history, frequency=1', '*Node Output, nset=MON', 'U1,',
           '*End Step']
    with open(name + '.inp', 'w') as f:
        f.write('\n'.join(L_) + '\n')
    return dict(n_el=len(elems), n_nd=len(nodes))


def peak_in_msg(name):
    """True if the .msg file of an earlier (maybe stopped) run already shows the peak: the load factor went down
    for at least 3 increments after its largest value."""
    if not os.path.exists(name + '.msg'):
        return False
    v = []
    with open(name + '.msg') as f:
        for line in f:
            if 'CURRENT LOAD PROPORTIONALITY FACTOR' in line:
                v.append(float(line.split()[-1]))
    return len(v) > 5 and v.index(max(v)) <= len(v) - 4


def run(name):
    if os.path.exists(name + '.odb') and os.path.exists(name + '.sta'):
        with open(name + '.sta') as f:
            txt = f.read().upper()
        if 'COMPLETED' in txt or peak_in_msg(name):
            return True, 0.0
    t0 = time.time()
    cmd = '"%s" job=%s cpus=%d interactive ask_delete=OFF' % (ABQ, name, NUM_CPUS) if ABQ != 'abaqus' \
        else 'abaqus job=%s cpus=%d interactive ask_delete=OFF' % (name, NUM_CPUS)
    subprocess.call(cmd, shell=True)
    return os.path.exists(name + '.odb'), time.time() - t0


def read_lpf(name):
    """Load proportionality factor of every converged increment, from the .msg file ("CURRENT LOAD PROPORTIONALITY
    FACTOR"), and the radial displacement of the monitor node from the .odb history output (if found)."""
    lpf = []
    with open(name + '.msg') as f:
        for line in f:
            if 'CURRENT LOAD PROPORTIONALITY FACTOR' in line:
                lpf.append(float(line.split()[-1]))
    u = []
    try:
        from odbAccess import openOdb
        odb = openOdb(name + '.odb', readOnly=True)
        try:
            st = odb.steps['Burst']
            for rk in st.historyRegions.keys():
                ho = st.historyRegions[rk].historyOutputs
                if 'U1' in ho.keys():
                    u = [v for _, v in ho['U1'].data][1:]       # first value = start of the step
        finally:
            odb.close()
    except Exception as e:                                     # the displacement is only extra information
        log('    (monitor displacement not read: %s)' % e)
    return [0.0] + lpf, [0.0] + u


def main():
    if not os.path.isdir(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    curve, (s0, su, epu, n, e0) = true_curve()
    log('=' * 100)
    log('Case 15 corroded pipe study started %s, %d cores' % (time.strftime('%Y-%m-%d %H:%M'), NUM_CPUS))
    log('X65 true curve: sigma = %.1f (1 + ep / %.5f)^%.4f; true UTS %.1f MPa at ep = %.4f' % (s0, e0, n, su, epu))
    rows = []
    for name, dt, L in RUNS + MESH_CHECK:
        mesh = MESH_FINE if name.endswith('_FINE') else MESH
        job = 'BP_' + name
        if ONLY and job != ONLY:
            continue
        info = write_input(job, dt, L, mesh)
        p_dnv = dnv_f101(dt, L)
        log('%s: d/t %.2f, L %.0f mm, %d elements, %d nodes; DNV-RP-F101 P_f = %.2f MPa'
            % (job, dt, L, info['n_el'], info['n_nd'], p_dnv))
        ok, wall = run(job)
        if not ok:
            log('    job failed - see %s.dat / .msg' % job)
            rows.append('%s,%g,%g,%d,,%.2f,,,%.0f,FAILED' % (job, dt, L, info['n_el'], p_dnv, wall))
            continue
        lpf, u = read_lpf(job)
        i = max(range(len(lpf)), key=lambda q: lpf[q])
        peaked = i < len(lpf) - 1 and lpf[-1] < lpf[i]
        if not peaked:
            # the pressure was still rising at the last increment: run again with longer steps and more increments
            job = job + '_X'
            write_input(job, dt, L, mesh, inc=200, arc_max=0.6)
            log('    peak not reached yet - running again as %s (200 increments, larger steps)' % job)
            ok, wall2 = run(job)
            wall += wall2
            if not ok:
                log('    job failed - see %s.dat / .msg' % job)
                rows.append('%s,%g,%g,%d,,%.2f,,,%.0f,FAILED' % (job, dt, L, info['n_el'], p_dnv, wall))
                continue
            lpf, u = read_lpf(job)
            i = max(range(len(lpf)), key=lambda q: lpf[q])
            peaked = i < len(lpf) - 1 and lpf[-1] < lpf[i]
        p_fe = lpf[i] * P_REF
        rows.append('%s,%g,%g,%d,%.2f,%.2f,%.1f,%s,%.0f,OK' % (job, dt, L, info['n_el'], p_fe, p_dnv,
                                                              100.0 * (p_fe / p_dnv - 1.0), 'yes' if peaked else 'NO', wall))
        log('    done in %.0f s; peak pressure %.2f MPa (DNV %.2f, FE/DNV %.3f); peak passed: %s; %d increments'
            % (wall, p_fe, p_dnv, p_fe / p_dnv, 'yes' if peaked else 'NO', len(lpf)))
        with open(job + '_curve.csv', 'w') as f:
            f.write('increment,pressure_MPa,U1_inner_under_patch_mm\n')
            for q, v in enumerate(lpf):
                f.write('%d,%.4f,%s\n' % (q, v * P_REF, ('%.4f' % u[q]) if q < len(u) else ''))
    with open('burst_results.csv', 'w') as f:
        f.write('job,d_over_t,L_mm,elements,P_FE_MPa,P_DNV_MPa,FE_vs_DNV_pct,peak_passed,wall_time_s,status\n')
        f.write('\n'.join(rows) + '\n')
    log('Finished %s. Results: burst_results.csv' % time.strftime('%Y-%m-%d %H:%M'))


if __name__ == '__main__':
    main()
