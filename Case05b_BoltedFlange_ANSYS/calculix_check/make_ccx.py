# -*- coding: utf-8 -*-
"""Independent check of the flange mesh in CalculiX (same nodes, bricks, contact and preload).
usage: python make_ccx.py SIZE_FACTOR Z_END_kN N_INC [GAP_MM] [UPRE_MM]   (needs make_flange_mesh.py in the same folder)   then: ccx -i <name>"""
import os, sys, math, numpy as np
import make_flange_mesh as M
STICK = os.environ.get('STICK', '2e5')
f, zend, ninc = float(sys.argv[1]), float(sys.argv[2]) * 1e3, int(sys.argv[3])
gap = float(sys.argv[4]) if len(sys.argv) > 4 else 0.
upre = float(sys.argv[5]) if len(sys.argv) > 5 else 1.328
name = os.environ.get('PRE', '') + 'ccx_f%g_Z%g_g%g' % (f, zend / 1e3, gap)
m, X, X0, P, r = M.build(f, gap); S = M.sets(X0, P, r)
TIED = os.environ.get('WASHER', 'tied') == 'tied'       # washers glued to the flange (they do not slip under preload)
MU = os.environ.get('MU', '0')                          # friction between the flange faces
if TIED:                                                # give the washer nodes the numbers of the flange nodes
    from scipy.spatial import cKDTree
    mp = {}
    for a, b in (('N_WU', 'N_SU'), ('N_WL', 'N_SL')):
        d, i = cKDTree(X0[S[b] - 1]).query(X0[S[a] - 1]); assert d.max() < 1e-6
        mp.update(zip(S[a].tolist(), S[b][i].tolist()))
    m.els = [[mp.get(q, q) for q in e] for e in m.els]
    S['N_SYM'] = np.array(sorted(set(S['N_SYM'].tolist()) - set(mp)))
FC = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
def faces(st, parts):
    st = set(st.tolist()); out = []
    for i, (e, p) in enumerate(zip(m.els, m.part), 1):
        if p in parts:
            for k, fc in enumerate(FC, 1):
                if all(e[q] in st for q in fc): out.append((i, k))
    return out
o = ['*NODE, NSET=NALL'] + ['%d,%.10g,%.10g,%.10g' % (i, *p) for i, p in enumerate(X, 1)]
pt = len(X) + 1
o += ['*NODE, NSET=PT', '%d,2840,0,0' % pt, '*ELEMENT, TYPE=C3D20R, ELSET=EALL']
for i, e in enumerate(m.els, 1):
    o += [','.join(map(str, [i] + e[:10])) + ',', ','.join(map(str, e[10:]))]
for k, v in S.items():
    if k != 'pts': o += ['*NSET, NSET=' + k] + ['%d,' % q for q in v]
cut = np.nonzero((P == 'B') & (abs(X[:, 2]) < 1e-6))[0] + 1
up = set(i for i, (e, p) in enumerate(zip(m.els, m.part), 1) if p == 'B' and X0[np.array(e) - 1, 2].mean() > 0)
def surf(n, fs): return ['*SURFACE, NAME=%s, TYPE=ELEMENT' % n] + ['%d,S%d' % q for q in fs]
for n, a, p in (('SFU', 'N_FU', 'U'), ('SFL', 'N_FL', 'L'), ('SSU', 'N_SU', 'U'), ('SSL', 'N_SL', 'L'), ('SWU', 'N_WU', 'B'), ('SWL', 'N_WL', 'B')):
    o += surf(n, faces(S[a], p))
cf = [q for q in faces(cut, 'B') if q[0] in up]; o += surf('SCUT', cf)
top = faces(S['N_TOP'], 'U')
o += ['*MATERIAL,NAME=ST', '*ELASTIC', '210000,0.3', '*SOLID SECTION,ELSET=EALL,MATERIAL=ST']
p = S['pts']; q = len(m.els)
sp = [(p['TOP'], 3), (p['HEAD'], 1), (p['HEAD'], 3), (p['NUT'], 1), (p['NUT'], 3)]
for d in (1, 3):
    o += ['*ELEMENT,TYPE=SPRING1,ELSET=SP%d' % d]
    for n, dd in sp:
        if dd == d: q += 1; o.append('%d,%d' % (q, n))
    o += ['*SPRING,ELSET=SP%d' % d, '%d' % d, '100.']
o += ['*SURFACE INTERACTION,NAME=FR', '*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=LINEAR', os.environ.get('KC', '2e5')] + (['*FRICTION', '%s,%s' % (MU, STICK)] if float(MU) else [])
for a, b in (('SFU', 'SFL'),) + (() if TIED else (('SWU', 'SSU'), ('SWL', 'SSL'))):
    o += ['*CONTACT PAIR,INTERACTION=FR,TYPE=SURFACE TO SURFACE' , '%s,%s' % (a, b)]
o += ['*PRE-TENSION SECTION,SURFACE=SCUT,NODE=%d' % pt, '0,0,-1']
o += ['*TRANSFORM,NSET=N_SIDE,TYPE=C', '0,0,0,0,0,1', '*BOUNDARY', 'N_SIDE,2,2', 'N_SYM,2,2', 'N_BOT,1,3']
out = ['*NODE PRINT,NSET=PT', 'RF,U', '*SECTION PRINT,SURFACE=SCUT,NAME=SC', 'SOF,SOM']
A = TH = math.pi / 140 / 2 * (3000. ** 2 - 2920. ** 2)
# preload by the shortening of the bolt (UPRE), which then stays locked; UPRE is chosen so that the bolt force is 1680 kN
# one step (a second step stopped the SPOOLES solver): time 0-1 preload, then ninc equal parts of the wall force
o += ['*AMPLITUDE,NAME=PRE', '0,0,1,1,1000,1', '*AMPLITUDE,NAME=WALL', '0,0,1,0,%d,1' % (1 + ninc)]
o += ['*STEP,INC=400', '*STATIC,DIRECT', '1.,%d.' % (1 + ninc), '*BOUNDARY,AMPLITUDE=PRE', '%d,1,1,%g' % (pt, upre)]
o += ['*DLOAD,AMPLITUDE=WALL'] + ['%d,P%d,%.8g' % (a, b, -zend / 2 / A) for a, b in top] + out
o += ['*NODE FILE', 'U', '*EL FILE', 'S', '*END STEP']
open(name + '.inp', 'w').write('\n'.join(o) + '\n'); print(name, len(cf), len(top))
