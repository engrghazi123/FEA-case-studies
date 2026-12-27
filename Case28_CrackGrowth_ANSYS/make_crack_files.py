# -*- coding: utf-8 -*-
"""ANSYS input files: fatigue crack growth (SMART) in a plate with holes, solid tetrahedra (SOLID187).
Plate and holes: Wagner tests, drawing in Alshoaibi 2022 (Materials 15, 2937). Units N, mm, MPa.
ANSYS y = 48 - (distance from the top edge). Thickness B is an ASSUMPTION (not given in the papers); the path does not depend on it.
python make_crack_files.py"""
import math, numpy as np, gmsh
W, HT, B, P = 50., 48., 4., 3600.
HOLES = [(10, 13, 5.), (10, 35, 5.), (28, 14, 4.), (40, 24, 2.), (35, 34, 4.)]; NOTCH, A0 = 1.7, 18.
C_, M_ = 1.02e-11*1000/math.sqrt(1000)**2.5, 2.5         # Paris: from m/cycle and MPa sqrt(m) to mm/cycle and MPa sqrt(mm)


def mesh(H, h, box, hb):
    y0 = HT - H; gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); o = gmsh.model.occ
    pl = o.addBox(0, 0, 0, W, HT, B); cut = [(3, o.addCylinder(x, HT-y, -1, 0, 0, B+2, r)) for x, y, r in HOLES]
    p = [o.addPoint(*q, -1) for q in ((-1, y0-2.5), (0, y0-2.5), (NOTCH, y0-1.5), (NOTCH, y0+1.5), (0, y0+2.5), (-1, y0+2.5))]
    L = [o.addLine(p[i], p[(i+1) % 6]) for i in range(6)]; s = o.addPlaneSurface([o.addCurveLoop(L)]); cut += [e for e in o.extrude([(2, s)], 0, 0, B+2) if e[0] == 3]
    v, _ = o.cut([(3, pl)], cut); q = [o.addPoint(*c) for c in ((NOTCH, y0, 0), (A0, y0, 0), (A0, y0, B), (NOTCH, y0, B))]
    f = o.addPlaneSurface([o.addCurveLoop([o.addLine(q[i], q[(i+1) % 4]) for i in range(4)])]); o.fragment(v, [(2, f)]); o.synchronize()
    F = gmsh.model.mesh.field; F.add('MathEval', 1); F.setString(1, 'F', '%g+0.25*Max(0,Sqrt((x-%g)*(x-%g)+(y-%g)*(y-%g))-1.2)' % (h, A0, A0, y0, y0))
    F.add('Box', 2)
    for k, val in dict(VIn=hb, VOut=2.2, XMin=box[0], XMax=box[1], YMin=box[2], YMax=box[3], ZMin=-1, ZMax=B+1, Thickness=6).items(): F.setNumber(2, k, val)
    F.add('Min', 3); F.setNumbers(3, 'FieldsList', [1, 2]); F.setAsBackgroundMesh(3)
    for k in ('MeshSizeFromPoints', 'MeshSizeExtendFromBoundary'): gmsh.option.setNumber('Mesh.' + k, 0)
    gmsh.option.setNumber('Mesh.MeshSizeFromCurvature', 24); gmsh.model.mesh.generate(3); gmsh.model.mesh.optimize('Netgen'); gmsh.model.mesh.setOrder(2)
    n, x, _ = gmsh.model.mesh.getNodes(); X = np.zeros((int(n.max())+1, 3)); X[n.astype(int)] = x.reshape(-1, 3); T = gmsh.model.mesh.getElementsByType(11)[1].reshape(-1, 10).astype(int); gmsh.finalize()
    T = T[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]                # gmsh -> ANSYS order (last two middle nodes change places)
    u, inv = np.unique(T, return_inverse=True); X = X[u]; T = inv.reshape(T.shape)
    a, b, c, d = (X[T[:, i]] for i in range(4)); vol = np.einsum('ij,ij->i', np.cross(b-a, c-a), d-a)/6
    if (vol < 0).any(): b_ = vol < 0; T[b_] = T[b_][:, [0, 2, 1, 3, 6, 5, 4, 7, 9, 8]]
    # open the crack: double the nodes of the crack face (not those on the front)
    tol = 1e-6; face = np.where((abs(X[:, 1]-y0) < tol) & (X[:, 0] < A0-tol))[0]; new = {k: len(X)+i for i, k in enumerate(face)}; X = np.vstack([X, X[face]])
    up = X[T[:, :4], 1].mean(1) > y0; mp = np.arange(len(X)); mp[face] = [new[k] for k in face]; T[~up] = mp[T[~up]]
    front = np.where((abs(X[:, 1]-y0) < tol) & (abs(X[:, 0]-A0) < tol))[0]
    return X, T, front, np.r_[face, front], np.r_[[new[k] for k in face], front], abs(vol).sum(), y0


def pin_forces(X, T):
    """cosine pressure on the loaded half of each pin hole, brought to the nodes with the 6-node face functions"""
    F = np.zeros((len(X), 3)); G = [(1/6, 1/6), (2/3, 1/6), (1/6, 2/3)]
    faces = np.vstack([T[:, k] for k in ([0, 1, 2, 4, 5, 6], [0, 1, 3, 4, 8, 7], [1, 2, 3, 5, 9, 8], [0, 2, 3, 6, 9, 7])])
    for k, (x, y, r) in enumerate(HOLES[:2]):
        y = HT - y; on = abs(np.hypot(X[:, 0]-x, X[:, 1]-y) - r) < 1e-4; fc = faces[on[faces].all(1)]; f = np.zeros_like(F); sg = 1 if k == 0 else -1
        for a, b in G:
            t = 1-a-b; N = np.array([t*(2*t-1), a*(2*a-1), b*(2*b-1), 4*t*a, 4*a*b, 4*b*t]); xy = np.einsum('a,eai->ei', N, X[fc]); ar = np.linalg.norm(np.cross(X[fc[:, 1]]-X[fc[:, 0]], X[fc[:, 2]]-X[fc[:, 0]]), axis=1)/2
            n = np.stack([(xy[:, 0]-x)/r, (xy[:, 1]-y)/r], 1); p = np.maximum(0, sg*n[:, 1])
            for d in (0, 1): np.add.at(f[:, d], fc, (p*n[:, d]*ar/3)[:, None]*N[None])
        F += f*P/abs(f[:, 1].sum())
    return F


POST = """/post1
*get,nst,active,0,set,nset
*cfopen,%(job)s_front,csv
*vwrite
('set,k,x,y,z,KI,KII,KIII,dK,da,dN')
*do,is,1,nst
set,,,,,,,is
*get,nn,cint,1,nnod
*do,k,1,nn
*get,nd,cint,1,node,k
*get,vx,cint,1,ctip,nd,contour,1,dtype,crdx
*get,vy,cint,1,ctip,nd,contour,1,dtype,crdy
*get,vz,cint,1,ctip,nd,contour,1,dtype,crdz
*get,v1,cint,1,ctip,nd,contour,3,dtype,k1
*get,v2,cint,1,ctip,nd,contour,3,dtype,k2
*get,v3,cint,1,ctip,nd,contour,3,dtype,k3
*get,vk,cint,1,ctip,nd,contour,1,dtype,dltk
*get,va,cint,1,ctip,nd,contour,1,dtype,dlta
*get,vn,cint,1,ctip,nd,contour,1,dtype,dltn
*vwrite,is,k,vx,vy,vz,v1,v2,v3,vk,va,vn
(f5.0,',',f5.0,9(',',e13.6))
*enddo
*enddo
*cfclos
! front face (z = 0) of every solved step: nodes, stress, movement and the elements on it, for the pictures
*do,is,1,nst,%(every)d
set,,,,,,,is
allsel
nsel,s,loc,z,-1e-4,1e-4
*get,nmx,node,0,num,max
*get,nct,node,0,count
*del,ms,,nopr
*del,ar,,nopr
*dim,ms,array,nmx
*dim,ar,array,nmx,7
*vget,ms(1),node,1,nsel
*vfill,ar(1,1),ramp,1,1
*vget,ar(1,2),node,1,loc,x
*vget,ar(1,3),node,1,loc,y
*vget,ar(1,4),node,1,u,x
*vget,ar(1,5),node,1,u,y
*vget,ar(1,6),node,1,s,eqv
*vget,ar(1,7),node,1,s,1
*cfopen,%(job)s_face%%is%%,csv
*vmask,ms(1)
*vwrite,ar(1,1),ar(1,2),ar(1,3),ar(1,4),ar(1,5),ar(1,6),ar(1,7)
('n,',f8.0,6(',',e13.6))
esln,s,0
*get,emx,elem,0,num,max
*del,me,,nopr
*del,en,,nopr
*dim,me,array,emx
*dim,en,array,emx,4
*vget,me(1),elem,1,esel
*do,j,1,4
*vget,en(1,j),elem,1,node,j
*enddo
*vmask,me(1)
*vwrite,en(1,1),en(1,2),en(1,3),en(1,4)
('e',4(',',f8.0))
*cfclos
allsel
*enddo
*get,ner,active,0,solu,ncmss
*cfopen,%(job)s_RESULT,txt
*vwrite,nst
('solved steps ',f6.0)
*cfclos
finish
"""


def write(job, H, nsub, h=.45, hb=.9, da=.6, every=1, box=(2, 42, 14, 34)):
    X, T, fr, up, lo, vol, y0 = mesh(H, h, box, hb); F = pin_forces(X, T); print(job, 'nodes', len(X), 'elements', len(T), 'volume %.1f' % vol, 'front nodes', len(fr), 'forces', F.sum(0).round(6), flush=True)
    assert len(X) < 120000
    g = lambda n: '\n'.join('nsel,a,,,%d' % (i+1) for i in n)
    with open(job + '_model.inp', 'w', newline='\r\n') as f:
        f.write('nblock,3,,%d\n(1i9,3e21.13e3)\n' % len(X)); f.writelines('%9d%21.13E%21.13E%21.13E\n'.replace('E', 'E') % (i+1, *x) for i, x in enumerate(X)); f.write('-1\n')
        for i in range(0, len(T)): t = T[i]+1; f.write('en,%d,%s\nemore,%d,%d\n' % (i+1, ','.join(map(str, t[:8])), t[8], t[9]))
        for nm, c in (('cfront', fr), ('csurf1', up), ('csurf2', lo)): f.write('nsel,none\n' + g(c) + '\ncm,%s,node\nallsel\n' % nm)
        for i in np.where(abs(F).max(1) > 1e-9)[0]: f.write('f,%d,fx,%.8e\nf,%d,fy,%.8e\n' % (i+1, F[i, 0], i+1, F[i, 1]))
        k = lambda *c: int(np.argmin(np.linalg.norm(X-c, axis=1)))+1
        f.write('d,%d,ux,0\nd,%d,uy,0\nd,%d,uz,0\nd,%d,uz,0\nd,%d,ux,0\nd,%d,uz,0\n' % ((k(W, 0, 0),)*3 + (k(0, 0, 0),) + (k(W, HT, 0),)*2))
    txt = """/batch
/filname,%(job)s,1
/title,Fatigue crack growth in a plate with holes, H = %(H)g mm
/nerr,200,100000
/prep7
et,1,187
mp,ex,1,211000
mp,nuxy,1,0.3
tb,cgcr,2,,,paris
tbdata,1,%(C).6e,%(M)g
mat,1
type,1
/input,%(job)s_model,inp
finish
/solu
antype,static
eqslv,sparse
kbc,1
cint,new,1
cint,type,sifs
cint,ctnc,cfront
cint,edir,cs,0,x
cint,norm,0,2
cint,surf,csurf1,csurf2
cint,ncon,5
cgrow,new,1
cgrow,cid,1
cgrow,method,smart,reme
cgrow,fcg,meth,lc
cgrow,fcg,srat,0
cgrow,sopt,damx,%(da)g
cgrow,sopt,mxan,40
cgrow,sopt,mnan,0.1
cgrow,fcoption,mtab,2,3
cgrow,rmcont,esize,%(h)g,comp,cfront
cgrow,stop,fbou
time,1
autots,off
nsubst,%(n)d,%(n)d,%(n)d
outres,erase
outres,all,none
outres,nsol,all
outres,esol,all
outres,cint,all
solve
finish
""" % dict(job=job, H=H, C=C_, M=M_, da=da, n=nsub, h=h) + POST % dict(job=job, every=every) + '/exit,nosave\n'
    open(job + '.inp', 'w', newline='\r\n').write(txt); np.savez(job + '_mesh.npz', X=X, T=T, F=F)


if __name__ == '__main__':
    import sys
    if 'test' in sys.argv: write('CG_T_test', 22.4, 4)
    if 'full' in sys.argv:
        for n, H, ns in (('CG_A', 22.4, 32), ('CG_B', 25.6, 40), ('CG_C', 23.2, 45)): write(n, H, ns)
