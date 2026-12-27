# -*- coding: utf-8 -*-
"""ANSYS input: many short slices of thin tube in ONE model (PLANE183, axisymmetric), each with its own pressure and temperature difference.
Constant pressure, temperature difference switched on and off again and again. No hardening, small movements.
model 'tube': closed ends, von Mises. python make_bree_files.py"""
import numpy as np
E, NU, SY, AL, RM = 200000., .3, 250., 1.2e-5, 100.


def write(job, pts, cyc, t=1., nr=16, ns=10, detail=()):
    ri = RM - t/2; n = len(pts); L = []; A = L.append
    A("""/batch
/filname,%s,1
/title,Tube slices with constant pressure and repeated through-wall temperature difference
/nerr,200,100000
/prep7
et,1,183,,,1
mp,ex,1,%g
mp,nuxy,1,%g
mp,alpx,1,%g
tb,plastic,1,,2,miso
tbpt,defi,0,%g
tbpt,defi,1,%g
mat,1
type,1
/nopr""" % (job, E, NU, AL, SY, SY))
    tb = []; npt = []; nid = 0; eid = 0; pr = []; h = t/2
    for k, (X, Y) in enumerate(pts):
        z0 = k*3*h; ids = {}
        for i in range(2*nr+1):
            for j in range(3):
                if i % 2 and j == 1: continue
                nid += 1; ids[i, j] = nid; tb.append((nid, k, i/nr-1)); A('n,%d,%.8f,%.8f' % (nid, ri + t*i/2/nr, z0 + h*j/2))
        for i in range(nr):
            eid += 1; a = 2*i; A('en,%d,%d,%d,%d,%d,%d,%d,%d,%d' % ((eid,) + tuple(ids[q] for q in ((a, 0), (a+2, 0), (a+2, 2), (a, 2), (a+1, 0), (a+2, 1), (a+1, 2), (a, 1)))))
        for i in range(2*nr+1): A('d,%d,uy,0' % ids[i, 0])
        top = [ids[i, 2] for i in range(2*nr+1)]; A('cp,%d,uy,%s' % (k+1, ','.join(map(str, top[:17])))); 
        for s in range(17, len(top), 16): A('cp,%d,uy,%s' % (k+1, ','.join(map(str, top[s:s+16]))))
        p = X*SY*t/ri; pr.append(p)                                    # equilibrium: p*ri = mean hoop stress * t
        A('sfe,%d,4,pres,,%.8e' % (eid-nr+1, p)); A('f,%d,fy,%.8e' % (top[0], p*np.pi*ri**2))
        npt.append((ids[2*nr, 0], ids[0, 0], ids[nr, 0], top[0], z0, eid-nr+1))
    A('/gopr\nesel,all\nfinish\n/solu\nantype,static\nnlgeom,off\ntref,0\nautots,off\nkbc,0\nnsubst,4,4,4\noutres,all,none\noutres,nsol,last\noutres,strs,last\noutres,epel,last\noutres,eppl,last\ncnvtol,f,100,1e-3\nneqit,60\ntime,1\nsolve')
    A('nsubst,%d,%d,%d\nautots,on' % (ns, 5*ns, ns))
    A('*do,ic,1,%d\n*use,%s_hot.mac\ntime,2*ic\nsolve\n*use,%s_cold.mac\ntime,2*ic+1\nsolve\n*enddo\nfinish' % (cyc, job, job))
    dT = [Y*SY*(1-NU)/E/AL for X, Y in pts]                            # half of the temperature difference
    for nm, q in (('hot', 1), ('cold', 0)): open('%s_%s.mac' % (job, nm), 'w', newline='\r\n').write('\n'.join('bf,%d,temp,%.8e' % (a, q*dT[k]*z) for a, k, z in tb)+'\n')
    A('/post1\n*get,nst,active,0,set,nset\n*cfopen,%s_strain,csv' % job); A("*dim,nm,array,%d" % n); A("*dim,nt,array,%d" % n)
    for k, q in enumerate(npt): A('nm(%d)=%d\nnt(%d)=%d' % (k+1, q[2], k+1, q[3]))
    A("""*vwrite
('step,k,ur_mm,uz_mm')
*do,is,1,nst
set,is,last
*do,k,1,%d
*get,u1,node,nm(k),u,x
*get,u2,node,nt(k),u,y
*vwrite,is,k,u1,u2
(f6.0,',',f6.0,2(',',e16.8))
*enddo
*enddo
*cfclos""" % n)
    for k in detail:                                               # stress and plastic strain through the wall, last two solved steps and the first ones
        A('*cfopen,%s_wall%d,csv' % (job, k+1))
        A("*vwrite\n('step,r_mm,hoop,axial,mises,ep_hoop')\n*do,iq,1,%d\nis=iq\nset,is,last\n*do,i,0,%d\nnd=node(%.8f+i*%.8f,%.8f,0)\nr1=nx(nd)\n*get,s3,node,nd,s,z\n*get,s2,node,nd,s,y\n*get,s4,node,nd,s,eqv\n*get,e3,node,nd,eppl,z\n*vwrite,is,r1,s3,s2,s4,e3\n(f6.0,5(',',e14.6))\n*enddo\n*enddo\n*cfclos" % (2*cyc+1, nr, ri, t/nr, npt[k][4]))
    A("*cfopen,%s_RESULT,txt\n*vwrite,nst\n('solved steps ',f6.0)\n*cfclos\nfinish\n/exit,nosave" % job)
    open(job+'.inp', 'w', newline='\r\n').write('\n'.join(L)+'\n'); np.savetxt(job+'_points.csv', [(k+1, *p) for k, p in enumerate(pts)], fmt='%g', delimiter=',', header='k,X,Y', comments=''); print(job, n, 'slices', nid, 'nodes', eid, 'elements', cyc, 'cycles')


if __name__ == '__main__':
    write('BR_T_test', [(.3, 1.5), (.6, 1.9), (.6, 3.0), (.9, 1.5)], 6, detail=(2,))
    g = [(x, y) for x in (.1, .2, .3, .4, .5, .6, .7, .8, .9, 1.) for y in (.5, 1., 1.5, 2., 2.5, 3., 3.5, 4., 5.)]
    write('BR_A_map', g, 30, detail=(41, 50))
