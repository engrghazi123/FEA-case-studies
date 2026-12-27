import sys, json, numpy as np, check_solver as C, make_run_files as R
ca,rl=float(sys.argv[1]),float(sys.argv[2]); P=C.Pair(ca,rl,h=.05,hr=.2); o=[]
for g in R.POS[int(sys.argv[3])::4]:
    r=P.solve(g,(135.3,239.3)); o.append([dict(g=g,th=x['th'],s0=x['share'][0],p0=x['pmax'][0],pm=max(x['pmax'].values()),r1=x['root1_0'],r2=x['root2_0']) for x in r])
json.dump(o,open('scan_%g_%g_%s.json'%(ca,rl,sys.argv[3]),'w'))
for j,T in enumerate((135.3,239.3)):
    th=np.array([q[j]['th'] for q in o])*C.G.RB1*1000; print(ca,rl,T,'TE pp um',(np.ptp(th)).round(1),'pmax',round(max(q[j]['pm'] for q in o)),'root',round(max(q[j]['r1'] for q in o)),round(max(q[j]['r2'] for q in o)))
if 0: print([(q[1]['g'],round(q[1]['s0'],2),round(q[1]['p0']),round(q[1]['pm']),round(q[1]['r1']),round(q[1]['r2'])) for q in o])
