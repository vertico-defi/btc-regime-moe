import sys
sys.path.insert(0,'src')
import numpy as np,pandas as pd
from historical_targets import midpoint_target,split_masks,conservative_net_long
from study import STEP

def test_path_and_boundary():
 t=np.arange(8)*STEP;p=np.arange(8,dtype=float);v=np.ones(8,bool);v[3]=False;y,ok=midpoint_target(t,p,v,2);assert ok.tolist()==[True,False,False,False,True,True,False,False];assert y[0]==2 and np.isnan(y[1]);t=np.delete(t,3);p=np.delete(p,3);v=np.ones(7,bool);_,ok=midpoint_target(t,p,v,2);assert not ok[1]
 base=pd.Timestamp('2026-01-01',tz='UTC').value//1000;ts=base+np.arange(10)*STEP;tr,va,ev=split_masks(ts,ts+2*STEP,np.ones(10,bool),'2026-01-01 00:02:00','2026-01-01 00:03:00','2026-01-01 00:05:00');assert tr.tolist()[:4]==[True,True,False,False] and not va[5] and ev[6]
 n,ok=conservative_net_long([100,100],[100.4,100.4],[.01,.0001],[.01,.01]);assert ok.tolist()==[True,False] and n[0]>.002 and np.isnan(n[1])
if __name__=='__main__':test_path_and_boundary();print('horizon, purge, gap, and executable depth tests passed')
