# CalculiX check: hot-spot SCFs from NAME_ccx.frd
import sys, csv, math, numpy as np
from make_tjoint_mesh import D, ALPHA
def eft(b, g, t, a=ALPHA):
    return dict(chord_saddle=g*t**1.1*(1.11-3*(b-.52)**2),
      chord_crown=g**.2*t*(2.65+5*(b-.65)**2)+t*b*(.25*a-3),
      brace_saddle=1.3+g*t**.52*a**.1*(.187-1.25*b**1.1*(b-.96)),
      brace_crown=3+g**1.2*(.12*math.exp(-4*b)+.011*b*b-.045)+b*t*(.1*a-1.2))
def hot(lines, b, g, tau):
    T=D/2/g; t=tau*T; rm=b*D/2-t/2; Rm=D/2-T/2; a=.2*math.sqrt(rm*t)
    B=dict(chord_saddle=math.pi*Rm/36,chord_crown=.4*(rm*t*Rm*T)**.25,brace_saddle=.65*math.sqrt(rm*t),brace_crown=.65*math.sqrt(rm*t))
    o={}
    for k,v in lines.items():
        d,s=np.array(v).T; sa,sb=np.interp([a,B[k]],d,s); o[k]=(sa+(sa-sb)*a/(B[k]-a))/100
    return o
if __name__=='__main__':
    E=eft(.6,12,.5); print('%-10s'%'Eft',{k:round(v,3) for k,v in E.items()})
    for n in sys.argv[1:]:
        S={}; U=[]; on=0
        for L in open(n+'_ccx.frd'):
            if L.startswith(' -4'): on={'STRESS':1,'DISP':2}.get(L.split()[1],0)
            elif L.startswith(' -1') and on==1: S[int(L[3:13])]=[float(L[13+12*i:25+12*i]) for i in range(6)]
            elif L.startswith(' -1') and on==2: U.append(float(L[25:37]))
        ln={}
        for r in csv.DictReader(open(n+'_lines.csv')):
            s=S[int(r['node'])]; m=np.array([[s[0],s[3],s[5]],[s[3],s[1],s[4]],[s[5],s[4],s[2]]])
            ln.setdefault(r['line'],[]).append((float(r['distance_from_toe_mm']),np.linalg.eigvalsh(m)[-1]))
        h=hot(ln,.6,12,.5); print('%-10s'%n,{k:round(v,3) for k,v in h.items()},{k:round(h[k]/E[k],3) for k in h},'max uy',max(U))
        print('   brace saddle line',[round(q[1]) for q in ln['brace_saddle'][::2]]); print('   chord saddle line',[round(q[1]) for q in ln['chord_saddle'][::2]])
