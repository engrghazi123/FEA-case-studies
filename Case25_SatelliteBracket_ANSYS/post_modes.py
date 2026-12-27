"""Reads the 24 modes from two ANSYS result files (SB_A_start_X.rst, SB_B_light_X.rst), adds them up for random vibration in the three directions
(same method as calculix_check/rv.py) and saves them for make_pictures.py. The sign of the modes comes from the CalculiX modes (same mesh)."""
import numpy as np
from ansys.mapdl import reader as r
import sys; sys.argv=['x']
import rv
for n in ('SB_A_start','SB_B_light'):
    q=r.read_binary('ans/%s_X.rst'%n); c=np.load(n+'_modes.npz')
    U=[];S=[]
    for i in range(24):
        nn,u=q.nodal_solution(i); U.append(u[:,:3]); n2,s=q.nodal_stress(i); S.append(s)
    U=np.array(U,'f8'); S=np.array(S,'f8'); print(n,U.shape,S.shape,nn[:3],nn[-1],np.isnan(S).mean(), c['X'].shape)
    # midside nodes: mean of corner nodes
    E=c['E']; 
    for a,b,m in ((0,1,4),(1,2,5),(2,0,6),(0,3,7),(1,3,8),(2,3,9)):
        S[:,E[:,m]]=(S[:,E[:,a]]+S[:,E[:,b]])/2
    # shift: bracket only average (rst averages across materials at pads - ignored outside pads)
    mac=np.einsum('mni,mni->m',U,c['U'])/np.sqrt(np.einsum('mni,mni->m',U,U)*np.einsum('mni,mni->m',c['U'],c['U']))
    print('mac',mac.round(3)); print('freq dev %', (np.abs(q.time_values[:24]/c['freq'][:24]-1)*100).max())
    g=c['gam'][:24]*np.sign(mac)[:,None]
    R=rv.rand(q.time_values[:24],g,U,S,int(c['ncg'])-1)
    for d in 'XYZ':
        v=3*R[d]['vm'][c['chk']]; k=c['chk'][v.argmax()]
        print(d,R[d]['grms'].round(2),v.max().round(2),k+1,c['X'][k])
    np.savez_compressed('ans/%s_ansys.npz'%n,freq=q.time_values[:24],gam=g,U=U.astype('f4'),S=S.astype('f4'),X=c['X'],E=E,M=c['M'],chk=c['chk'],**{'vm'+d:3*R[d]['vm'] for d in 'XYZ'},f=R['X']['f'],**{'H'+d:R[d]['Hu'] for d in 'XYZ'},ncg=c['ncg'],fix=c['fix'])
