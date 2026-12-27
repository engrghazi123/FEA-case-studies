# -*- coding: utf-8 -*-
"""Writes the ANSYS input files of the rotor runs (python make_rotor_files.py). Units: m, N, kg, s. Shaft axis = X.
RO_A_beam   beam model, bearings as in the paper (cross-coupled), whirl speeds 0-100,000 rpm
RO_B_iso    beam model, equal stiffness in all directions, critical speeds
RO_C_solid  3D solid model of the shaft, same bearings as A
RO_D_unbal  beam model with bearing damping, response to an unbalanced disk, 0-60,000 rpm
RO_T_test   beam model, 2 speeds + solid model at 0 rpm on a coarse mesh"""
import math, sys
import numpy as np
import rotor_check as R
cm = .01; PIL = (90001, 90002, 90003, 90011, 90012)                          # pilot nodes: disk, bearing 1, bearing 2, bearing grounds
SPEED = [0, 1000] + list(range(10000, 100001, 10000)); C_B = 1000.; UNB = 1e-5     # bearing damping N s/m (assumed); disk unbalance kg m (= 10 g mm, assumed)
HEAD = "/BATCH\n/NOPR\n/TITLE,%s\n/PREP7\nMP,EX,1,%g\nMP,PRXY,1,%g\nMP,DENS,1,%g\n"


def beams(ns=3):
    zs = [s[0] for s in R.SEC] + [R.END]; s = 'ET,1,BEAM188\nKEYOPT,1,3,2              ! quadratic shape functions\n'; n = 1; s += 'N,1,0\n'; at = {0.: 1}
    for i, (z, di, do) in enumerate(R.SEC):
        s += 'SECTYPE,%d,BEAM,%s\nSECOFFSET,CENT\nSECDATA,%s\nTYPE,1\nMAT,1\nSECNUM,%d\n' % (i + 1, 'CTUBE' if di else 'CSOLID', ('%.6f,%.6f,24' % (di/2*cm, do/2*cm)) if di else '%.6f,24,4' % (do/2*cm), i + 1)
        for j in range(ns): n += 1; s += 'N,%d,%.7f\nE,%d,%d\n' % (n, (z + (zs[i+1] - z)*(j + 1)/ns)*cm, n - 1, n)
        at[round(zs[i+1], 3)] = n
    s += 'D,ALL,UX,0\nD,ALL,ROTX,0              ! no stretching and twisting, only bending\n'
    return s, at[R.DISK['z']], [at[b] for b in R.BEAR], n


def solid(hx, nc=8, dr=.36):
    """block mesh: square core in the middle and rings outside, 20-node bricks; returns text, number of nodes, sections"""
    zs = [s[0] for s in R.SEC] + [R.END]; Rr = sorted({round(s[2]/2, 3) for s in R.SEC} | {round(s[1]/2, 3) for s in R.SEC if s[1]}); rings = [Rr[0]]
    for a, b in zip(Rr[:-1], Rr[1:]): k = max(1, int(math.ceil((b - a)/dr - 1e-6))); rings += [a + (b - a)*(j + 1)/k for j in range(k)]
    c = .55*rings[0]; nt = 4*nc; X2 = []; Q = []; rad = []                       # points of the cross-section, quads, level (0 = core)
    ix = {}
    for i in range(nc + 1):
        for j in range(nc + 1): ix['c', i, j] = len(X2); u, v = 2*i/nc - 1, 2*j/nc - 1; X2.append((c*u*math.sqrt(1 - .25*v*v)*1.0, c*v*math.sqrt(1 - .25*u*u)))
    for i in range(nc):
        for j in range(nc): Q.append((ix['c', i, j], ix['c', i+1, j], ix['c', i+1, j+1], ix['c', i, j+1])); rad.append(0)
    edge = [(i, 0) for i in range(nc)] + [(nc, j) for j in range(nc)] + [(nc - i, nc) for i in range(nc)] + [(0, nc - j) for j in range(nc)]; prev = [ix['c', i, j] for i, j in edge]
    th = [math.atan2(X2[p][1], X2[p][0]) for p in prev]
    for k, r in enumerate(rings):
        cur = []
        for t in th: cur.append(len(X2)); X2.append((r*math.cos(t), r*math.sin(t)))
        for a in range(nt): b = (a + 1) % nt; Q.append((prev[a], cur[a], cur[b], prev[b])); rad.append(k + 1)
        prev = cur
    X2 = np.array(X2); lev = [0.] + rings; xs = []; el = []; sec = []
    ax = [0.]
    for i in range(len(R.SEC)):
        k = max(1, int(round((zs[i+1] - zs[i])/hx)))
        for j in range(k): sec.append(i); ax.append(zs[i] + (zs[i+1] - zs[i])*(j + 1)/k)
    N = {}; P = []; E8 = []
    def node(l, p):
        if (l, p) not in N: N[l, p] = len(P); P.append((ax[l], *X2[p]))
        return N[l, p]
    for l, i in enumerate(sec):
        di, do = R.SEC[i][1]/2, R.SEC[i][2]/2
        for q, r in zip(Q, rad):
            lo, hi = (0, rings[0]) if r == 0 else (lev[r-1] if r > 1 else 0, lev[r])
            if (hi <= do + 1e-6) and ((lo >= di - 1e-6) if di else True): E8.append([node(l, p) for p in q] + [node(l+1, p) for p in q])
    P = np.array(P); mid = {}; PP = [tuple(p) for p in P]; E20 = []; r0 = rings[0] - 1e-6
    for e in E8:
        m = []
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)):
            k = tuple(sorted((e[a], e[b])))
            if k not in mid:
                q = (P[k[0]] + P[k[1]])/2; ra, rb = np.hypot(*P[k[0]][1:]), np.hypot(*P[k[1]][1:])
                if abs(ra - rb) < 1e-6 and ra > r0: q[1:] *= ra/np.hypot(*q[1:])
                mid[k] = len(PP); PP.append(tuple(q))
            m.append(mid[k])
        E20.append(e + m)
    return np.array(PP)*cm, np.array(E20), dict(rings=rings)


def solid_text(hx, nc):
    P, E, _ = solid(hx, nc); assert len(P) < 126000, len(P)
    s = 'ET,1,SOLID186\nTYPE,1\nMAT,1\n' + ''.join('N,%d,%.8g,%.8g,%.8g\n' % (i + 1, *p) for i, p in enumerate(P)); s += ''.join('EN,%d,%s\nEMORE,%s\nEMORE,%s\n' % (i + 1, *[','.join(str(v + 1) for v in e[a:b]) for a, b in ((0, 8), (8, 16), (16, 20))]) for i, e in enumerate(E))
    # axis nodes: no axial movement (true for bending); one opposite pair of surface nodes: no twist (true for bending)
    axis = np.where(np.hypot(P[:, 1], P[:, 2]) < 1e-7)[0] + 1; s += ''.join('D,%d,UX,0\n' % i for i in axis); z = R.BEAR[0]*cm; k = np.where(abs(P[:, 0] - z) < 1e-7)[0]; y = P[k, 1]*1e6 - 1e9*(abs(P[k, 2]) > 1e-6)
    a = k[np.argmax(y)]; b = k[np.argmin(np.where(abs(P[k, 2]) > 1e-6, 1e9, P[k, 1]))]; assert abs(P[a, 1] + P[b, 1]) < 1e-9 and abs(P[a, 1]) > .005
    s += 'CE,1,0,%d,UZ,1,%d,UZ,-1\n' % (a + 1, b + 1)
    return s, P, E


def pilots(kind, at=None):
    """disk mass and bearings; solid model: the pilot node follows the average movement of its cross-section"""
    s = 'ET,2,MASS21\nR,2,%g,%g,%g,%g,%g,%g\nET,3,COMBI214\nKEYOPT,3,2,1               ! bearing plane YZ\nKEYOPT,3,3,0\nR,3,KB11,KB11,KB12,KB12,CBE,CBE\n' % (*[R.DISK['m']]*3, R.DISK['Ip'], R.DISK['Id'], R.DISK['Id'])
    if kind == 'solid':
        for p, z in zip(PIL[:3], (R.DISK['z'], *R.BEAR)): s += 'N,%d,%.7f,0,0\n' % (p, z*cm)
        d, b = PIL[0], PIL[1:3]
    else: d, b = at
    s += 'TYPE,2\nREAL,2\nE,%d\nTYPE,3\nREAL,3\n' % d
    for q, g, z in zip(b, PIL[3:], R.BEAR): s += 'N,%d,%.7f,0.1,0\nE,%d,%d\nD,%d,ALL,0\n' % (g, z*cm, q, g, g)
    if kind == 'solid':
        for p, z, f in zip(PIL[:3], (R.DISK['z'], *R.BEAR), ('ALL', 'UXYZ', 'UXYZ')): s += 'NSEL,S,LOC,X,%.7f,%.7f\nNSEL,U,NODE,,90000,99999\nRBE3,%d,%s,ALL\nALLSEL\n' % (z*cm - 1e-6, z*cm + 1e-6, p, f)
    return s, d, b


def modal(job, title, kind, ns=3, hx=.35, nc=8, speeds=SPEED, k=(3.503e7, -8.756e6), nm=10, shape=False, clear=''):
    s = HEAD % (title, R.E, R.NU, R.RHO) + 'KB11=%g\nKB12=%g\nCBE=0\n' % k
    if kind == 'beam': t, d, b, n = beams(ns); s += t; p, d, b = pilots(kind, (d, b)); s += p; nn = n
    else: t, P, E = solid_text(hx, nc); s += t; p, d, b = pilots(kind); s += p; nn = len(P); print(job, 'solid', len(P), 'nodes', len(E), 'elements')
    s += 'ALLSEL\n*GET,NNOD,NODE,0,COUNT\nFINISH\n/SOLU\nANTYPE,MODAL\n%s\nMXPAND,%d\nCORIOLIS,ON,,,ON\n' % ('MODOPT,DAMP,%d,,,ON' % nm if kind == 'beam' else 'MODOPT,QRDAMP,%d,1,,ON' % (nm + 14), nm)
    s += '*DIM,SPD,ARRAY,%d\n' % len(speeds) + ''.join('SPD(%d)=%g\n' % (i + 1, v) for i, v in enumerate(speeds))
    s += "*DO,I,1,%d\n  OMEGA,SPD(I)*ACOS(-1)/30\n  SOLVE\n*ENDDO\nFINISH\n/POST1\n*CFOPEN,%s_RESULT,txt\n*VWRITE,NNOD\n('nodes',F10.0)\n*VWRITE\n('speed_rpm, mode, whirl_rpm, then real and imaginary part of UY and UZ at the disk')\n" % (len(speeds), job)
    s += '*DO,I,1,%d\n  *DO,J,1,%d\n    SET,I,J\n    *GET,FR,ACTIVE,0,SET,FREQ\n    *GET,A1,NODE,%d,U,Y\n    *GET,A2,NODE,%d,U,Z\n    SET,I,J,,1\n    *GET,B1,NODE,%d,U,Y\n    *GET,B2,NODE,%d,U,Z\n    FR=FR*60\n    SP=SPD(I)\n    *VWRITE,SP,J,FR,A1,A2,B1,B2\n(F10.1,F6.0,F14.3,4E14.5)\n  *ENDDO\n*ENDDO\n*CFCLOS\n' % (len(speeds), nm, d, d, d, d)
    s += '/SHOW,PNG\n/VIEW,1,-1,-1,2\n/ESHAPE,1\nEPLOT\n/SHOW,CLOSE\n'
    s += 'PRCAMP,,1,RPM\nFINISH\n/EXIT,NOSAVE\n'; return s


def unbalance(job, n=600, rmax=60000.):
    t, d, b, nn = beams(3); s = HEAD % ('Rotor, response to unbalance', R.E, R.NU, R.RHO) + 'KB11=%g\nKB12=%g\nCBE=%g\n' % (3.503e7, -8.756e6, C_B) + t; p, d, b = pilots('beam', (d, b)); s += p
    s += 'ESEL,S,TYPE,,1,2\nCM,ROTOR,ELEM\nALLSEL\nF,%d,FY,%g                 ! unbalance m*e (kg m), turns with the shaft: ANSYS multiplies by the speed squared\nF,%d,FZ,0,%g\nFINISH\n/SOLU\nANTYPE,HARMIC\nHROPT,FULL\nHROUT,OFF\nSYNCHRO,,ROTOR\nHARFRQ,0,%g\nNSUBST,%d\nKBC,1\nCMOMEGA,ROTOR,1\nCORIOLIS,ON,,,ON\nOUTRES,NSOL,ALL\nSOLVE\nFINISH\n' % (d, UNB, d, -UNB, rmax/60, n)
    s += "/POST26\nNUMVAR,60\nLINES,%d\n" % (n + 10); v = 2
    for q in (d, *b, nn):
        for c in 'YZ': s += 'NSOL,%d,%d,U,%s\n' % (v, q, c); v += 1
    s += '*DIM,T,ARRAY,%d\n*DIM,A,ARRAY,%d,16\nVGET,T(1),1\n' % (n, n)
    for i in range(8): s += 'VGET,A(1,%d),%d,,0\nVGET,A(1,%d),%d,,1\n' % (2*i + 1, i + 2, 2*i + 2, i + 2)
    s += "*CFOPEN,%s_response,csv\n*VWRITE\n('freq_Hz: disk Y re, im, disk Z re, im; bearing 1; bearing 2; shaft end')\n*VWRITE,T(1),%s\n(F10.3,16E13.5)\n*CFCLOS\nFINISH\n" % (job, ','.join('A(1,%d)' % (i + 1) for i in range(16)))
    s += "/POST1\n*CFOPEN,%s_RESULT,txt\n*VWRITE\n('done')\n*CFCLOS\nFINISH\n/EXIT,NOSAVE\n" % job; return s


if __name__ == '__main__':
    W = lambda n, s: open(n + '.inp', 'w').write(s); K = (3.503e7, -8.756e6)
    a = modal('RO_T1_beam', 'Rotor test, beams', 'beam', speeds=[0, 100000]); W('RO_T1_beam', a); W('RO_T2_solid', modal('RO_T2_solid', 'Rotor test, solid', 'solid', hx=.7, nc=4, speeds=[0, 100000], nm=6)); W('RO_T3_unbal', unbalance('RO_T3_unbal', 60))
    W('RO_A_beam', modal('RO_A_beam', 'Rotor, beams, bearings with cross stiffness', 'beam')); W('RO_B_iso', modal('RO_B_iso', 'Rotor, beams, equal bearings', 'beam', k=(4.378e7, 0.)))
    W('RO_C_solid', modal('RO_C_solid', 'Rotor, 3D solid', 'solid', hx=.32, nc=6, nm=6)); W('RO_C2_solid_fine', modal('RO_C2_solid_fine', 'Rotor, 3D solid, fine', 'solid', hx=.25, nc=6, nm=6, speeds=[0, 100000])); W('RO_D_unbal', unbalance('RO_D_unbal'))
