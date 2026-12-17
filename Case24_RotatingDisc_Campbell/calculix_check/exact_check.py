# exact stationary check: Kirchhoff annular plate, clamped at r=a, free at r=b (Bessel solution), vs Ritz
import numpy as np, math, sys
from scipy import special as S
from scipy.optimize import brentq
sys.path.insert(0,'.'); import disc_theory as dt
a,b,t,E,nu,rho=50.,250.,4.,210000.,0.3,7.85e-9
Dp=E*t**3/12/(1-nu**2)
def cols(n,k,r):
    out=[]
    for name in 'jykI':
        if name=='j': f=lambda x,m:S.jvp(n,x,m)
        elif name=='y': f=lambda x,m:S.yvp(n,x,m)
        elif name=='k': f=lambda x,m:S.ivp(n,x,m)
        else: f=lambda x,m:S.kvp(n,x,m)
        out.append([f(k*r,m)*k**m for m in range(4)])
    return out
def det(n,k):
    Fa=cols(n,k,a); Fb=cols(n,k,b); r=b
    M=np.array([[F[0] for F in Fa],[F[1] for F in Fa],
       [F[2]+nu*(F[1]/r-n*n*F[0]/r**2) for F in Fb],
       [F[3]+F[2]/r-F[1]/r**2-n*n*(2-nu)*F[1]/r**2+n*n*(3-nu)*F[0]/r**3 for F in Fb]])
    M=M/np.abs(M).max(axis=0); return np.linalg.det(M)
for n in range(0,7):
    ks=np.linspace(2e-3,0.06,4000); v=np.array([det(n,k) for k in ks]); roots=[]
    for i in range(len(ks)-1):
        if np.sign(v[i])!=np.sign(v[i+1]) and abs(v[i])<0.5 and abs(v[i+1])<0.5:
            roots.append(brentq(lambda k:det(n,k),ks[i],ks[i+1]))
    ex=[k**2*math.sqrt(Dp/(rho*t))/(2*math.pi) for k in roots[:2]]
    rz=dt.ritz_freqs(n,0,a,b,t,E,nu,rho)[:2]
    print(n,'exact',['%.2f'%f for f in ex],'ritz',['%.2f'%f for f in rz])
