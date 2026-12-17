import sys, math
sys.path.insert(0,'/tmp/L23'); import pipe_collapse as p
D,t,f0=101.95,2.910,0.00216
NT,NC,NA=2,16,40
ro=D/2; lh=p.LEN_D*D/2; a=f0*D/4
def g(i,j,k): return 1+i+(2*NT+1)*(j+(2*NC+1)*k)
used=set(); els=[]
for k in range(NA):
  for j in range(NC):
    for i in range(NT):
      I,J,K=2*i,2*j,2*k
      c=[(I,J,K),(I+2,J,K),(I+2,J+2,K),(I,J+2,K),(I,J,K+2),(I+2,J,K+2),(I+2,J+2,K+2),(I,J+2,K+2)]
      mid=[(I+1,J,K),(I+2,J+1,K),(I+1,J+2,K),(I,J+1,K),(I+1,J,K+2),(I+2,J+1,K+2),(I+1,J+2,K+2),(I,J+1,K+2),
           (I,J,K+1),(I+2,J,K+1),(I+2,J+2,K+1),(I,J+2,K+1)]
      ids=[g(*q) for q in c+mid]; used.update(ids); els.append((ids, i==NT-1))
L=['*NODE']
for k in range(2*NA+1):
  for j in range(2*NC+1):
    th=0.5*math.pi*j/(2*NC); w=a*math.cos(2*th)
    for i in range(2*NT+1):
      n=g(i,j,k)
      if n not in used: continue
      r=ro-t+t*i/(2*NT)+w; x,y=r*math.cos(th),r*math.sin(th)
      if j==2*NC: x=0.
      if j==0: y=0.
      L.append('%d,%.6f,%.6f,%.6f'%(n,x,y,lh*k/(2*NA)))
L.append('*ELEMENT,TYPE=C3D20R,ELSET=PIPE')
for e,(ids,o) in enumerate(els,1):
  L.append('%d,%s,'%(e,','.join(map(str,ids[:15])))); L.append(','.join(map(str,ids[15:])))
L.append('*ELSET,ELSET=OUTER'); L+= [str(e) for e,(ids,o) in enumerate(els,1) if o]
def ns(name,ids):
  L.append('*NSET,NSET=%s'%name); L.extend(str(x) for x in ids if x in used)
ns('SYMX',[g(i,2*NC,k) for k in range(2*NA+1) for i in range(2*NT+1)])
ns('SYMY',[g(i,0,k) for k in range(2*NA+1) for i in range(2*NT+1)])
ns('SYMZ',[g(i,j,0) for j in range(2*NC+1) for i in range(2*NT+1)])
ns('ENDMID',[g(NT,j,2*NA) for j in range(2*NC+1)])
mend=g(NT,NC,2*NA)
endall=[x for x in (g(i,j,2*NA) for j in range(2*NC+1) for i in range(2*NT+1)) if x in used and x!=mend]
ns('NMON',[g(2*NT,2*NC,0),g(2*NT,0,0),g(2*NT,NC,0)])
L+=['*SOLID SECTION,ELSET=PIPE,MATERIAL=STEEL','*MATERIAL,NAME=STEEL','*ELASTIC','193000,0.3','*BOUNDARY','SYMX,1,1','SYMY,2,2','SYMZ,3,3','ENDMID,1,2','*EQUATION']
for n in endall: L+=['2','%d,3,1.,%d,3,-1.'%(n,mend)]
L+=['*STEP','*BUCKLE','4','*DLOAD','OUTER,P4,1.0','*CLOAD','%d,3,%.6g'%(mend,-math.pi*D*D/16),'*NODE PRINT,NSET=NMON','U','*END STEP']
open('q20_LBA.inp','w').write('\n'.join(L)+'\n')
print(len(els),'elements', mend in used)
