# -*- coding: utf-8 -*-
"""Check without ANSYS: modes from CalculiX, then the random vibration sum in Python (all modes with their correlation).
    python rv.py NAME [key=value ...]   (builds the mesh, runs CalculiX, prints the summary)
Von Mises stress: root mean square after Segalman et al., the same idea that ANSYS uses for SEQV in a PSD analysis."""
import sys, json, subprocess, re, os
import numpy as np
from make_bracket_mesh import build
NM, ZETA, G = int(os.environ.get("NM", 24)), 0.05, 9810.
PSD_F, PSD_G = np.array([20., 50., 800., 2000.]), np.array([.026, .16, .16, .026])   # GSFC-STD-7000B Table 2.4-3, qualification
os.environ.setdefault('OMP_NUM_THREADS', '1')


def psd(f):
    return np.where((f < 20) | (f > 2000), 0, np.exp(np.interp(np.log(f), np.log(PSD_F), np.log(PSD_G))))


def modes(name, m):
    X, E, M, info = m['X'], m['E'], m['M'], m['info']
    os.makedirs('ccx', exist_ok=True); p = 'ccx/' + name
    with open(p + '.inp', 'w') as f:
        f.write('*NODE,NSET=NALL\n' + ''.join('%d,%.9g,%.9g,%.9g\n' % (i + 1, *v) for i, v in enumerate(X)))
        for k in (1, 2):
            f.write('*ELEMENT,TYPE=C3D10,ELSET=E%d\n' % k + ''.join('%d,%s\n' % (i + 1, ','.join(map(str, E[i] + 1))) for i in np.where(M == k)[0]))
        f.write('*NSET,NSET=NFIX\n' + ',\n'.join(str(v + 1) for v in m['fix']) + '\n')
        nb = np.unique(E[M == 1]); f.write('*NSET,NSET=NB\n' + ',\n'.join(str(v + 1) for v in nb) + '\n')
        for k, e, nu, r in ((1, 71700., .33, 2.81e-9), (2, 700000., .3, info['rho2'])):
            f.write('*MATERIAL,NAME=M%d\n*ELASTIC\n%g,%g\n*DENSITY\n%.8e\n*SOLID SECTION,ELSET=E%d,MATERIAL=M%d\n' % (k, e, nu, r, k, k))
        f.write('*BOUNDARY\nNFIX,1,3\n*STEP\n*FREQUENCY\n%d\n*NODE FILE\nU\n*EL FILE\nS\n*END STEP\n' % NM)
    with open(p + '.log', 'w') as l: subprocess.run(['ccx', '-i', p], stdout=l, stderr=l)
    d = open(p + '.dat').read()
    num = r'[-+]?\d*\.\d+(?:[EeDd][-+]?\d+)?'
    fr = [list(map(float, x.split())) for x in d.split('REAL PART  IMAGINARY PART')[-1].split('P A R T')[0].splitlines()[0:] if re.match(r'\s+\d+\s+[\d.E+-]+\s', x)]
    freq = np.array([x[3] for x in fr])[:NM]
    b = d.split('P A R T I C I P A T I O N   F A C T O R S')[1].split('E F F E C T I V E')[0]
    gam = np.array([list(map(float, x.split()))[1:4] for x in b.splitlines() if re.match(r'\s+\d+\s+[-\d.]', x)])
    # frd: displacement and stress blocks
    n = len(X); U, S = [], []; cur = None
    for l in open(p + '.frd'):
        if l.startswith(' -4'):
            k = l.split()[1]; cur = None
            if k == 'DISP': cur = np.zeros((n, 3)); U.append(cur); w = 3
            elif k == 'STRESS': cur = np.zeros((n, 6)); S.append(cur); w = 6
        elif l.startswith(' -1') and cur is not None:
            cur[int(l[3:13]) - 1] = [float(l[13 + 12*i:25 + 12*i]) for i in range(w)]
        elif l.startswith(' -3'): cur = None
    for e in ('.frd', '.inp', '.eig', '.12d', '.cvg', '.sta'):
        if os.path.exists(p + e): os.remove(p + e)
    return freq, gam, np.array(U), np.array(S)


def rand(freq, gam, U, S, node, zeta=ZETA, f=None):
    """unit acceleration (g rms, xyz response for each direction) and stress covariance -> von Mises rms at all nodes"""
    if f is None:
        f = np.unique(np.concatenate([np.geomspace(20, 2000, 3000)] + [w*(1 + zeta*np.linspace(-8, 8, 161)) for w in freq]))
        f = f[(f >= 20) & (f <= 2000)]
    w, W = 2*np.pi*f, 2*np.pi*freq; Sa = psd(f)
    Hd = 1/(W[:, None]**2 - w**2 + 2j*zeta*W[:, None]*w)
    out = {}
    A = np.eye(6)*3; A[:3, :3] = 1.5*np.eye(3) - .5      # von Mises: s.A.s, components xx yy zz xy yz zx
    for d in range(3):
        q = gam[:, d, None]*Hd                            # modal coordinate per unit base acceleration (sign has no effect)
        ab = np.einsum('mk,mf->kf', U[:, node], q*w**2); ab[d] += 1
        grms = np.sqrt(np.trapezoid(np.abs(ab)**2*Sa, f, axis=1))
        Q = np.trapezoid((q[:, None]*q.conj()[None]).real*Sa, f, axis=2)*G**2
        vm = np.sqrt(np.einsum('mni,ij,mk,knj->n', S, A, Q, S, optimize=True).clip(0))
        out['XYZ'[d]] = dict(grms=grms, vm=vm, Hu=ab, f=f)
    return out


def run(name, keep=False, **kw):
    m = build(name, write=False, **kw); fr, gam, U, S = modes(name, m)
    r = rand(fr, gam, U, S, m['info']['ncg'] - 1)
    s = dict(m['info'], f=[round(x, 1) for x in fr], effmass=(gam**2*1000).round(3).tolist())
    for d in 'XYZ':
        v = r[d]['vm'][m['chk']]; k = m['chk'][v.argmax()]
        i = 'XYZ'.index(d); j = int(np.argmax(gam[:, i]**2))
        s[d] = dict(unit_grms=float(r[d]['grms'][i]), sig3=float(3*v.max()), at=m['X'][k].round(1).tolist(), node=int(k) + 1,
                    main_mode=j + 1, miles=float(np.sqrt(np.pi/2*fr[j]/(2*ZETA)*psd(fr[j]))))
    if keep: np.savez_compressed(name + '_modes.npz', freq=fr, gam=gam, U=U.astype('f4'), S=S.astype('f4'), X=m['X'], E=m['E'], M=m['M'], chk=m['chk'], fix=m['fix'], ncg=m['info']['ncg'])
    json.dump(s, open('ccx/' + name + '.json', 'w'), indent=1)
    return s


if __name__ == '__main__':
    kw = {k: float(v) for k, v in (a.split('=') for a in sys.argv[2:])}
    s = run(sys.argv[1], keep=True, **kw); s['effmass'] = s['effmass'][:8]; print(json.dumps(s))
