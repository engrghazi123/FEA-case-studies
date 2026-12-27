import numpy as np, sys
from post_bree import read
F=sys.argv[1] if len(sys.argv)>1 else 'res'
p,h=read(F,'BR_A_map'); o=np.load('own_grid_tube.npy')[1:,:,0]; ga=(h[-1]-h[-6])/5*1e6; go=(o[-1]-o[-6])/5*1e6
a=ga>5; b=go>5; print('ANSYS growing',a.sum(),'own',b.sum(),'different',[(p[i,1],p[i,2],ga[i].round(1),go[i].round(1)) for i in np.where(a!=b)[0]])
m=a&b; r=ga[m]/go[m]; print('ratio growth per cycle',r.min().round(3),np.median(r).round(3),r.max().round(3)); t=h[-1]/o[-1]; print('ratio total',t.min().round(3),np.median(t).round(3),t.max().round(3), 'max strain %',h.max()*100)
print('growth small ones',sorted(ga[~a].round(2))[-8:])
np.savetxt('results_growth.csv',np.c_[p[:,1:3],h[-1]*100,o[-1]*100,ga,go,a],fmt=['%.1f','%.1f','%.4f','%.4f','%.2f','%.2f','%d'],delimiter=',',header='X_pressure,Y_thermal,growth30_ANSYS_percent,growth30_own_percent,growth_per_cycle_ANSYS_1e-6,growth_per_cycle_own_1e-6,grows',comments='')
