# -*- coding: utf-8 -*-
r"""
L24 - ROTATING DISC: centrifugal stresses and CAMPBELL DIAGRAM (critical speeds), Abaqus/Standard, S8R shells.

DISC (my picks): thin steel disc, bore / clamping radius a = 50 mm, outer radius b = 250 mm, thickness t = 4 mm
  (a circular-saw-blade / thin rotor disc proportion), E = 210 GPa, nu = 0.3, rho = 7850 kg/m^3, linear elastic
  (largest von Mises stress, clamped disc: 233 MPa at 9000 rpm, 317 MPa at 10500 rpm).
MODEL: full 360 deg disc, S8R shells on a polar grid (NR elements radially x NT around, uniform), written node by node
  by this script (no Abaqus/CAE). Shell normal +z (counter-clockwise node order), so local 1 = global x, 2 = global y.
LOAD: *DLOAD CENTRIF about the z axis. Magnitude = omega^2 (Abaqus 2024/2025 element library: "magnitude is input as
  omega^2"; checked in the TEST against the closed-form stresses - a wrong magnitude would show at once).
JOBS
  FREE_<mesh>  : disc free at bore and rim (only rigid-body motion held: all nodes U3 = 0, three rim nodes in-plane),
                 static, linear, 6000 rpm -> radial and hoop stress vs the closed form (Timoshenko & Goodier).
  CAMP_<mesh>  : disc clamped at the bore (all dofs of the inner-edge nodes = 0). Steps: frequency at 0 rpm, then for
                 each speed a static step (NLGEOM=YES, centrifugal load) followed by a frequency step (perturbation
                 about the spinning, pre-stressed state = stress stiffening). Rotating-frame frequencies; every mode is
                 classified by its number of nodal diameters n and nodal circles s (from the U3 mode shape).
  CAMP_M_NONLG : same as CAMP_M but NLGEOM=NO and only 0 / 9000 rpm: shows that without NLGEOM the frequency step does
                 not see the spin pre-stress (the frequencies stay at the 0 rpm values).
CHECK (disc_theory.py, independent of Abaqus): closed-form stresses (free bore) and the 2 x 2 solution (clamped bore);
  Rayleigh-Ritz frequencies of the pre-stressed Kirchhoff plate (equal to the exact Bessel solution at 0 rpm within
  0.01 %, 16 Dec). Stationary frame: f = f_rot +/- n rpm / 60; critical speed where f_rot = n rpm / 60.
CHAINS: TEST = CAMP_M with 0 / 4500 / 9000 rpm + FREE_M (about 3-5 min); FULL = meshes C, M, F (all speeds) + NONLG.
RUN: abaqus python disc_campbell.py  (env DISC_CHAIN = TEST / FULL, DISC_CPUS, ABQ_CMD, DISC_WORK). UNITS: mm N MPa s.
"""
from __future__ import print_function
import os
import sys
import math
import subprocess
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import disc_theory as dt

A, B, T = 50.0, 250.0, 4.0
E, NU, RHO = 210000.0, 0.3, 7.85e-9
MESH = {'C': (8, 48), 'M': (16, 96), 'F': (32, 192)}           # (NR, NT) elements radially, around
SPEEDS_FULL = [0, 1500, 3000, 4500, 6000, 7500, 9000, 10500]   # rpm (n = 6 critical speed ~9050 rpm by Ritz)
SPEEDS_TEST = [0, 4500, 9000]
RPM_STRESS = 6000.0
NMODES = 40
CHAIN = os.environ.get('DISC_CHAIN', 'TEST').strip().upper()
NUM_CPUS = int(os.environ.get('DISC_CPUS', '4'))
ABQ = os.environ.get('ABQ_CMD', 'abaqus').strip().strip('"')
WRITE_ONLY = os.environ.get('DISC_WRITE_ONLY', '0').strip() == '1'
WORK_DIR = os.environ.get('DISC_WORK', 'results_L24')


def log(msg):
    print(msg)
    with open('run_log_%s.txt' % CHAIN, 'a') as f:
        f.write(msg + '\n')


def w_of(rpm):
    return rpm * 2.0 * math.pi / 60.0


class Mesh(object):
    def __init__(self, nr, nt):
        self.nr, self.nt = nr, nt
        self.ni, self.nj = 2 * nr + 1, 2 * nt
        self.r = [A + i * (B - A) / (2.0 * nr) for i in range(self.ni)]
        self.th = [j * 2.0 * math.pi / self.nj for j in range(self.nj)]

    def nid(self, i, j):
        return 1 + i * self.nj + (j % self.nj)

    def exists(self, i, j):
        return not (i % 2 == 1 and j % 2 == 1)

    def nodes(self):
        for i in range(self.ni):
            for j in range(self.nj):
                if self.exists(i, j):
                    yield self.nid(i, j), self.r[i] * math.cos(self.th[j]), self.r[i] * math.sin(self.th[j])

    def eid(self, I, J):
        return 1 + I * self.nt + J

    def elements(self):
        for I in range(self.nr):
            for J in range(self.nt):
                i0, i1, j0, jm, j1 = 2 * I, 2 * I + 2, 2 * J, 2 * J + 1, 2 * J + 2
                n = self.nid
                yield self.eid(I, J), [n(i0, j0), n(i1, j0), n(i1, j1), n(i0, j1),
                                       n(i0 + 1, j0), n(i1, jm), n(i0 + 1, j1), n(i0, jm)]


def lines_of(ids, per=12):
    ids = list(ids)
    return '\n'.join(', '.join(str(x) for x in ids[k:k + per]) for k in range(0, len(ids), per))


def write_input(name, m, kind, speeds, nlgeom=True):
    L = ['*HEADING', 'L24 rotating disc %s, a %.0f b %.0f t %.1f mm, mesh %d x %d S8R' % (name, A, B, T, m.nr, m.nt),
         '*NODE']
    L += ['%d, %.6f, %.6f, 0.0' % nd for nd in m.nodes()]
    L.append('*ELEMENT, TYPE=S8R, ELSET=DISC')
    L += ['%d, %s' % (e, ', '.join(str(x) for x in c)) for e, c in m.elements()]
    L.append('*NSET, NSET=BORE')
    L.append(lines_of(m.nid(0, j) for j in range(m.nj)))
    L.append('*NSET, NSET=ALLN')
    L.append(lines_of(nd[0] for nd in m.nodes()))
    L.append('*ELSET, ELSET=EROW')                                   # radial row of elements at theta = 0 .. dtheta
    L.append(lines_of(m.eid(I, 0) for I in range(m.nr)))
    L += ['*SHELL SECTION, ELSET=DISC, MATERIAL=STEEL', '%.4f, 5' % T,
          '*MATERIAL, NAME=STEEL', '*ELASTIC', '%.1f, %.3f' % (E, NU), '*DENSITY', '%.4e' % RHO]
    if kind == 'FREE':
        q = m.nj // 4
        L += ['*BOUNDARY', 'ALLN, 3, 3',
              '%d, 2, 2' % m.nid(m.ni - 1, 0), '%d, 2, 2' % m.nid(m.ni - 1, 2 * q), '%d, 1, 1' % m.nid(m.ni - 1, q)]
        L += ['*STEP, NAME=SPIN%d' % RPM_STRESS, '*STATIC', '1.0, 1.0',
              '*DLOAD', 'DISC, CENTRIF, %.6f, 0., 0., 0., 0., 0., 1.' % w_of(RPM_STRESS) ** 2,
              '*OUTPUT, FIELD', '*NODE OUTPUT', 'U', '*ELEMENT OUTPUT, ELSET=EROW', 'S',
              '*END STEP']
    else:
        L += ['*BOUNDARY', 'BORE, ENCASTRE']
        for k, rpm in enumerate(speeds):
            if rpm > 0:
                L += ['*STEP, NAME=S%d, NLGEOM=%s, INC=50' % (rpm, 'YES' if nlgeom else 'NO'), '*STATIC',
                      '0.5, 1.0, 1e-4, 0.5',
                      '*DLOAD', 'DISC, CENTRIF, %.6f, 0., 0., 0., 0., 0., 1.' % w_of(rpm) ** 2,
                      '*OUTPUT, FIELD', '*NODE OUTPUT', 'U', '*ELEMENT OUTPUT, ELSET=EROW', 'S', '*END STEP']
            L += ['*STEP, NAME=F%d' % rpm, '*FREQUENCY, EIGENSOLVER=LANCZOS, NORMALIZATION=DISPLACEMENT', '%d,' % NMODES,
                  '*OUTPUT, FIELD', '*NODE OUTPUT', 'U', '*END STEP']
    with open(name + '.inp', 'w') as f:
        f.write('\n'.join(L) + '\n')


def run(name):
    def done():
        if not os.path.exists(name + '.sta'):
            return False
        s = open(name + '.sta').read().upper()
        return 'COMPLETED' in s or 'HAS NOT BEEN COMPLETED' in s
    if done():
        log('    %s: .sta already shows an end - not run again (move the old files aside to re-run)' % name)
        return True, 0.0
    t0 = time.time()
    cmd = '"%s" job=%s cpus=%d interactive ask_delete=OFF' % (ABQ, name, NUM_CPUS) if ABQ != 'abaqus' \
        else 'abaqus job=%s cpus=%d interactive ask_delete=OFF' % (name, NUM_CPUS)
    subprocess.call(cmd, shell=True)
    return os.path.exists(name + '.odb'), time.time() - t0


def block_dict(fo):
    out = {}
    for blk in fo.bulkDataBlocks:
        for lab, d in zip(blk.nodeLabels, blk.data):
            out[int(lab)] = np.array(d, float)
    return out


def classify(m, U):
    """n nodal diameters, s nodal circles, out-of-plane fraction from a mode shape U {node: (u1,u2,u3)}."""
    tot = sum(float(np.dot(v, v)) for v in U.values())
    oop = sum(float(v[2] ** 2) for v in U.values()) / max(tot, 1e-30)
    rim = np.array([U[m.nid(m.ni - 1, j)][2] for j in range(m.nj)])
    c = np.fft.rfft(rim)
    n = int(np.argmax(np.abs(c[:m.nj // 4])))
    jj = range(0, m.nj, 2)
    th = np.array([m.th[j] for j in jj])
    ref = c[n]
    proj = []
    for i in range(2, m.ni):
        ci = np.sum(np.array([U[m.nid(i, j)][2] for j in jj]) * np.exp(-1j * n * th))
        proj.append(float(np.real(ci * np.conj(ref))))
    proj = np.array(proj)
    big = np.abs(proj) > 1e-3 * np.abs(proj).max()
    sg = np.sign(proj[big])
    s = int(np.sum(sg[1:] != sg[:-1]))
    return n, s, oop


def post_camp(name, m, speeds):
    from odbAccess import openOdb
    odb = openOdb(name + '.odb', readOnly=True)
    rows = []
    srows = []
    try:
        for rpm in speeds:
            st = odb.steps['F%d' % rpm]
            for k in range(1, len(st.frames)):
                fr = st.frames[k]
                U = block_dict(fr.fieldOutputs['U'])
                n, s, oop = classify(m, U)
                rows.append((rpm, fr.mode, fr.frequency, n, s, oop))
            if rpm > 0 and abs(rpm - RPM_STRESS) < 1e-6:
                srows = stress_row(odb.steps['S%d' % rpm].frames[-1], m, 'clamped', rpm)
    finally:
        odb.close()
    return rows, srows


def stress_row(fr, m, bore, rpm):
    fo = fr.fieldOutputs['S']
    lab = list(fo.componentLabels)
    i11, i22, i12 = lab.index('S11'), lab.index('S22'), lab.index('S12')
    acc = {}
    for v in fo.values:
        acc.setdefault(v.elementLabel, []).append((v.data[i11], v.data[i22], v.data[i12]))
    out = []
    th = math.pi / m.nt                                   # centroid angle of the theta = 0 .. dtheta row
    c, s = math.cos(th), math.sin(th)
    for I in range(m.nr):
        e = m.eid(I, 0)
        s11, s22, s12 = np.mean(np.array(acc[e]), axis=0)
        sr = s11 * c * c + s22 * s * s + 2 * s12 * s * c
        sth = s11 * s * s + s22 * c * c - 2 * s12 * s * c
        rc = A + (I + 0.5) * (B - A) / m.nr
        srt, stt, _ = dt.disc_stress(np.array([rc]), A, B, E, NU, RHO, w_of(rpm), bore)
        out.append((rc, sr, sth, float(srt[0]), float(stt[0])))
    return out


def post_free(name, m):
    from odbAccess import openOdb
    odb = openOdb(name + '.odb', readOnly=True)
    try:
        fr = odb.steps['SPIN%d' % RPM_STRESS].frames[-1]
        srows = stress_row(fr, m, 'free', RPM_STRESS)
        U = block_dict(fr.fieldOutputs['U'])
        u_rim = U[m.nid(m.ni - 1, 0)][0]
        u_bore = U[m.nid(0, 0)][0]
    finally:
        odb.close()
    return srows, u_bore, u_rim


def write_csv(fn, head, rows):
    with open(fn, 'w') as f:
        f.write(head + '\n')
        for r in rows:
            f.write(','.join(('%.6g' % x) if isinstance(x, float) else str(x) for x in r) + '\n')


def stress_report(tag, srows):
    pk = max(abs(r[4]) for r in srows)
    er = max(abs(r[1] - r[3]) for r in srows) / pk
    et = max(abs(r[2] - r[4]) for r in srows) / pk
    log('    %s stresses at %d rpm (element row at theta ~ 0): peak hoop FE %.2f / theory %.2f MPa; largest error'
        ' radial %.2f %%, hoop %.2f %% of the peak hoop stress -> %s'
        % (tag, RPM_STRESS, max(r[2] for r in srows), max(r[4] for r in srows), 100 * er, 100 * et,
           'OK' if max(er, et) < 0.03 else 'CHECK (load magnitude / units?)'))
    return er, et


def freq_report(name, rows, speeds):
    """compare the lowest s = 0 out-of-plane mode of each n with Ritz; log critical speeds from the FE data."""
    fe = {}
    for (rpm, mode, f, n, s, oop) in rows:
        if oop > 0.9 and s == 0 and n <= 6 and (rpm, n) not in fe:
            fe[(rpm, n)] = f
    worst = 0.0
    for rpm in speeds:
        txt = []
        for n in range(7):
            rz = dt.ritz_freqs(n, rpm, A, B, T, E, NU, RHO)[0]
            if (rpm, n) in fe:
                e = fe[(rpm, n)] / rz - 1.0
                worst = max(worst, abs(e))
                txt.append('n%d %.1f (%+.2f%%)' % (n, fe[(rpm, n)], 100 * e))
            else:
                txt.append('n%d -' % n)
        log('    %5d rpm, f_rot FE (vs Ritz): %s' % (rpm, ', '.join(txt)))
    log('    largest FE / Ritz difference (s = 0, n = 0-6): %.2f %%' % (100 * worst))
    for n in range(1, 7):
        pts = [(rpm, fe[(rpm, n)] - n * rpm / 60.0) for rpm in speeds if (rpm, n) in fe]
        for (r0, g0), (r1, g1) in zip(pts[:-1], pts[1:]):
            if g0 > 0 >= g1:
                rc = r0 + (r1 - r0) * g0 / (g0 - g1)
                log('    critical speed n = %d (backward wave stands still): FE about %.0f rpm (linear between speeds)'
                    % (n, rc))
    return fe


def main():
    if not os.path.isdir(WORK_DIR):
        os.makedirs(WORK_DIR)
    os.chdir(WORK_DIR)
    log('L24 rotating disc, chain %s, %s, %d CPUs, solver %s' % (CHAIN, time.strftime('%Y-%m-%d %H:%M'), NUM_CPUS, ABQ))
    log('disc a %.0f b %.0f t %.1f mm, E %.0f nu %.2f rho %.3e' % (A, B, T, E, NU, RHO))
    if CHAIN == 'TEST':
        jobs = [('FREE_M', 'M', 'FREE', [RPM_STRESS], True), ('CAMP_M_TEST', 'M', 'CAMP', SPEEDS_TEST, True)]
    else:
        jobs = []
        for k in ('C', 'M', 'F'):
            jobs += [('FREE_' + k, k, 'FREE', [RPM_STRESS], True), ('CAMP_' + k, k, 'CAMP', SPEEDS_FULL, True)]
        jobs.append(('CAMP_M_NONLG', 'M', 'CAMP', [0, 9000], False))
    for (name, mk, kind, speeds, nl) in jobs:
        m = Mesh(*MESH[mk])
        log('%s: %s, mesh %s (%d x %d S8R, %d elements), speeds %s rpm%s'
            % (name, kind, mk, m.nr, m.nt, m.nr * m.nt, speeds, '' if nl else ', NLGEOM=NO'))
        write_input(name, m, kind, speeds, nl)
        if WRITE_ONLY:
            cmd = '"%s" job=%s datacheck interactive ask_delete=OFF' % (ABQ, name) if ABQ != 'abaqus' \
                else 'abaqus job=%s datacheck interactive ask_delete=OFF' % name
            subprocess.call(cmd, shell=True)
            continue
        ok, wall = run(name)
        if not ok:
            log('    %s failed - see %s.dat / .msg' % (name, name))
            continue
        log('    run time %.0f s' % wall)
        try:
            if kind == 'FREE':
                srows, ub, ur = post_free(name, m)
                write_csv('L24_stress_%s.csv' % name, 'r_mm,sr_FE,st_FE,sr_theory,st_theory', srows)
                stress_report('free disc', srows)
                _, _, uth = dt.disc_stress(np.array([A, B]), A, B, E, NU, RHO, w_of(RPM_STRESS), 'free')
                log('    radial displacement bore %.5f mm (theory %.5f), rim %.5f mm (theory %.5f)'
                    % (ub, uth[0], ur, uth[1]))
            else:
                rows, srows = post_camp(name, m, speeds)
                write_csv('L24_freq_%s.csv' % name, 'rpm,mode,f_rot_Hz,n_diam,s_circ,out_of_plane_frac', rows)
                if srows:
                    write_csv('L24_stress_%s.csv' % name, 'r_mm,sr_FE,st_FE,sr_theory,st_theory', srows)
                    stress_report('clamped disc', srows)
                fe = freq_report(name, rows, speeds)
                if 0 in speeds and 9000 in speeds and (0, 2) in fe and (9000, 2) in fe:
                    log('    stress stiffening n = 2: %.1f Hz at 0 rpm -> %.1f Hz at 9000 rpm (%s)'
                        % (fe[(0, 2)], fe[(9000, 2)], 'present' if fe[(9000, 2)] > 1.2 * fe[(0, 2)]
                           else 'NOT present - frequency step does not see the spin'))
        except Exception:
            log('    post-processing error:\n' + traceback.format_exc())
    log('Done (chain %s).' % CHAIN)


if __name__ == '__main__':
    main()
