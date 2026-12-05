import sys
sys.path.insert(0,'src')
import numpy as np
from study import STEP
from no_stop_labels import sampled_labels,buy_asks,sell_bids

def test_depth_and_exit():
 n=100;t=np.arange(n,dtype='int64')*STEP;ap=np.tile(np.linspace(100,101.9,20),(n,1));bp=np.tile(np.linspace(99.9,98,20),(n,1));q=np.full((n,20),10.);valid=np.ones(n,bool);avail=t-100_000;qty,ok=buy_asks(ap[:1],q[:1]);assert ok[0] and np.isclose(qty[0],10.)
 bp[2:4]+=1.;status,pnl,event,worst,amount=sampled_labels(t,avail,valid,ap,q,bp,q);assert status[0]=='target_fill' and event[0]==3 and pnl[0]>=2
 bp[3]-=1.;status,pnl,event,worst,amount=sampled_labels(t,avail,valid,ap,q,bp,q);assert status[0]=='target_slipped' and event[0]==3 and pnl[0]<2
 valid[3]=False;status,pnl,event,worst,amount=sampled_labels(t,avail,valid,ap,q,bp,q);assert status[0]=='unknown_path' and np.isnan(pnl[0])
 valid[:]=True;bp[:]=np.linspace(99.9,98,20);status,pnl,event,worst,amount=sampled_labels(t,avail,valid,ap,q,bp,q);assert status[0]=='expiry' and event[0]==62 and pnl[0]<0
if __name__=='__main__':test_depth_and_exit();print('size walk, delayed confirmation, slipped exit, missing path and timeout tests passed')
