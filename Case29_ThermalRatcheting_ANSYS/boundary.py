import numpy as np, sys
from bree_check import run
x=np.array([.18,.2,.25,.3,.4,.5,.55,.6,.65,.7,.75,.8,.9,1.0,1.1]); lo=np.full(len(x),.05); hi=np.full(len(x),9.)
for i in range(8):
    y=(lo+hi)/2; h=run(x,y,'tube',25,8,50); d=(h[-1]-h[-4])[:,0]/3*1e6; r=d>2.; hi=np.where(r,y,hi); lo=np.where(r,lo,y)
np.savetxt('own_boundary.csv',np.c_[x,(lo+hi)/2],fmt='%.4f',delimiter=',',header='X,Y',comments=''); print(np.c_[x,(lo+hi)/2,x*(lo+hi)/2].round(3))
