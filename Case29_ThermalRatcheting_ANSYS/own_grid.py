import numpy as np, sys
from bree_check import run
p=np.loadtxt('results_ansys/BR_A_map_points.csv',delimiter=',',skiprows=1); m=sys.argv[1]
h=run(p[:,1],p[:,2],m,30,10,80); np.save('own_grid_%s.npy'%m,h); d=(h[-1]-h[-2])[:,0]*1e6
if m=='tube': print(d.reshape(10,9).round(1))
