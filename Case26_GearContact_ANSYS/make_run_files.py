# -*- coding: utf-8 -*-
"""Writes the ANSYS input files of the gear contact runs (python make_run_files.py). One job = many positions of the gears, solved one after the other."""
import math, sys
import numpy as np
import gear_mesh as G
E_, NU = 210000., .3                                                       # steel
STAGE = dict(K3=35.3, K4=60.8, K5=94.1, K6=135.3, K7=183.4, K8=239.3)       # pinion torque, N m
FINE, TEST = dict(h=.05, hmid=.02, hr=.08), dict(h=.12, hr=.25)
MAIN = dict(h=.04, hr=.12)
CA, LR = .04, 5.8                                                          # tip relief: 40 micrometres at the tip, over 5.8 mm of roll length (the double-contact part)
POS = [round(-10.4 + .65 * i, 2) for i in range(33)]                        # contact position of tooth pair 0 from the pitch point, mm


def lst(name, ids):
    ids = [int(i) for i in ids]; s = 'CMBLOCK,%s,NODE,%d\n(8i10)\n' % (name, len(ids))
    return s + '\n'.join(''.join('%10d' % v for v in ids[i:i + 8]) for i in range(0, len(ids), 8)) + '\n'


def model(job, ms):
    """nodes are given in the turned axes of each gear, so the same file serves every position"""
    n1, e1 = len(ms[0]['X']), len(ms[0]['E']); s = []
    s.append('/NOPR\n/PREP7\nET,1,PLANE183,1\nKEYOPT,1,3,2                 ! 6-node triangle, plane strain\nMP,EX,1,%g\nMP,PRXY,1,%g' % (E_, NU))
    s.append('ET,2,TARGE169\nET,3,CONTA172\nKEYOPT,3,10,2\nMP,MU,2,0')
    for k, m in enumerate(ms):
        s.append('LOCAL,%d,0,0,%g,0,-ANG%d*180/ACOS(-1)      ! axes of gear %d, turned clockwise' % (21 + k, G.A * k, k + 1, k + 1))
        s += ['N,%d,%.9g,%.9g' % (i + 1 + n1 * k, *v) for i, v in enumerate(m['X'])]
        s.append('CSYS,0\nTYPE,1\nMAT,1\nREAL,1')
        s += ['EN,%d,%s' % (i + 1 + e1 * k, ','.join(str(v + 1 + n1 * k) for v in e)) for i, e in enumerate(m['E'])]
    s = '\n'.join(s) + '\n'
    s += lst('BORE1', ms[0]['bore'] + 1) + lst('BORE2', ms[1]['bore'] + 1 + n1)
    for i, t in enumerate(sorted(ms[0]['flank'])): s += lst('PF%d' % (i + 1), ms[0]['flank'][t] + 1) + lst('WF%d' % (i + 1), ms[1]['flank'][-t] + 1 + n1)
    for i in (1, 2, 3):
        s += 'R,%d,,,5.0,-0.0001\nREAL,%d\nMAT,2\nTYPE,3\nCMSEL,S,PF%d\nESLN,S,0\nESURF\nTYPE,2\nCMSEL,S,WF%d\nESLN,S,0\nESURF\nALLSEL\n' % (10 + i, 10 + i, i, i)
    rb = G.BORE[0]
    s += 'LOCAL,31,1,0,0,0,0\nCMSEL,S,BORE1\nNROTAT,ALL\nD,ALL,UX,0\nCP,1,UY,ALL\n*GET,NM,NODE,0,NUM,MIN\nALLSEL\nCSYS,0\nCMSEL,S,BORE2\nD,ALL,ALL,0\nALLSEL\nFINISH\n'
    s += '/SOLU\nANTYPE,STATIC\nNLGEOM,OFF\nOUTRES,ALL,LAST\nAUTOTS,ON\nEQSLV,SPARSE\n'
    s += 'NSUBST,2,50,1\nD,NM,UY,-0.006            ! turn the pinion a little until the teeth press on each other\nSOLVE\nDDELE,NM,UY\n'
    s += '*DO,I,1,NT\n  F,NM,FY,-TQ(I)*1000/(%g*%g)     ! then the torque, N per mm of face width\n  NSUBST,4,100,2\n  SOLVE\n  *GET,CV(I),ACTIVE,0,SOLU,CNVG\n*ENDDO\nFINISH\n' % (rb, G.B)
    # results: corner nodes only, because ANSYS keeps no stress at middle nodes
    s += '/POST1\nCSYS,0\nRSYS,0\n*GET,NMAX,NODE,0,NUM,MAX\n*DO,I,1,NT\n  SET,I+1,LAST\n  *DEL,A,,NOPR\n  *DEL,MSK,,NOPR\n  *DIM,A,ARRAY,NMAX,8\n  *DIM,MSK,ARRAY,NMAX\n'
    s += '  *VGET,A(1,1),NODE,1,LOC,X\n  *VGET,A(1,2),NODE,1,LOC,Y\n  *VGET,A(1,3),NODE,1,U,X\n  *VGET,A(1,4),NODE,1,U,Y\n'
    s += '  ESEL,S,TYPE,,1\n  NSLE,S,CORNER\n  *VGET,MSK(1),NODE,1,NSEL\n  *VGET,A(1,5),NODE,1,S,EQV\n  *VGET,A(1,6),NODE,1,S,1\n  *VGET,A(1,7),NODE,1,S,3\n  ALLSEL\n'
    s += '  ESEL,S,TYPE,,3\n  NSLE,S\n  *VGET,A(1,8),NODE,1,CONT,PRES\n  ALLSEL\n'
    s += "  KK=KP+I-1\n  *CFOPEN,%%JB%%_%%KK%%,csv\n  *VWRITE,'x','y','ux','uy','seqv','s1','s3','pres'\n(A8,7(',',A8))\n  *VMASK,MSK(1)\n" .replace('%%', '%')
    s += '  *VWRITE,SEQU,A(1,1),A(1,2),A(1,3),A(1,4),A(1,5),A(1,6),A(1,7),A(1,8)\n(F8.0,2(\',\',F10.5),2(\',\',F10.6),4(\',\',F9.2))\n  *CFCLOS\n'
    s += '  *CFOPEN,%JB%_LIST,txt,,APPEND\n  TQI=TQ(I)\n  CVI=CV(I)\n  *VWRITE,KK,GPOS,TQI,CVI\n(F6.0,F10.3,F10.2,F6.0)\n  *CFCLOS\n*ENDDO\n'
    # pictures of the first position
    s += '*IF,PIC,EQ,1,THEN\n  /SHOW,PNG\n  /RGB,INDEX,100,100,100,0\n  /RGB,INDEX,0,0,0,15\n  EPLOT\n  /AUTO,1\n  /FOCUS,1,0,%g,0\n  /DIST,1,9\n  EPLOT\n  /CONTOUR,ALL,9,0,,450\n  PLNSOL,S,EQV\n  /SHOW,CLOSE\n*ENDIF\nFINISH\n' % G.RW1
    open(job + '_model.inp', 'w').write(s)


def job(name, mesh, pos, torque=(239.3,), ca=0., relief=0.):
    ms = [G.mesh(G.Gear(k, ca, relief), **mesh) for k in (0, 1)]; model(name, ms); n = [len(m['X']) for m in ms]
    s = '/BATCH\n! %s: FZG type C gear pair, %d position(s), %d nodes\n' % (name, len(pos), sum(n))
    for i, g in enumerate(pos):
        a, _, _ = G.angles(g)
        s += "FINISH\n/CLEAR,NOSTART\n/TITLE,Gear contact, position %.2f mm from the pitch point\nJB='%s'\nKP=%d\nGPOS=%.4f\nPIC=%d\nNT=%d\n*DIM,TQ,ARRAY,NT\n*DIM,CV,ARRAY,NT\n" % (g, name, i * len(torque) + 1, g, i == len(pos) // 2, len(torque))
        s += ''.join('TQ(%d)=%g\n' % (j + 1, t) for j, t in enumerate(torque)) + 'ANG1=%.10f\nANG2=%.10f\n/INPUT,%s_model,inp\n' % (*a, name)
    s += "*CFOPEN,%s_RESULT,txt\n*VWRITE\n('all positions done')\n*CFCLOS\nFINISH\n/EXIT,NOSAVE\n" % name
    open(name + '.inp', 'w').write(s)
    np.savez_compressed(name + '_mesh.npz', n1=n[0], pos=pos, torque=torque, ca=ca, relief=relief, E=np.concatenate([ms[0]['E'], ms[1]['E'] + n[0]]), X=np.concatenate([m['X'] for m in ms]), ang=[G.angles(g)[0] for g in pos],
        **{'%s%d_%d' % (p, k, t): m['flank' if p == 'fl' else 'fillet'][t if p == 'fl' else (t, 1)] + n[0] * k for k, m in enumerate(ms) for t in (-1, 0, 1) for p in ('fl', 'fi')})
    print(name, n, sum(n)); return ms


if __name__ == '__main__':
    what = sys.argv[1:] or ['test']
    if 'test' in what: job('GC_T_test', TEST, [0., -6.5], (60.8, 239.3))
    if 'full' in what:
        job('GC_D_stages', MAIN, [0.], tuple(STAGE.values()))
        job('GC_C_fine', FINE, [0., -3.9, 3.9, -9.75, 9.75])
        job('GC_A_norelief', MAIN, POS)
        job('GC_B_relief', MAIN, POS, ca=CA, relief=LR)
