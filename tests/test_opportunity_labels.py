import sys
sys.path.insert(0,'src')
import numpy as np
from study import STEP
from opportunity_labels import label_grid

def test_first_hit_missing_and_timeout():
 t=np.arange(40,dtype='int64')*STEP;ask=np.full(40,100.);bid=np.full(40,100.);qty=np.full(40,.01);book=t-100_000;valid=np.ones(40,bool);bid[2]=100.4;bid[3]=99.5;label,event,reason,worst=label_grid(t,ask,bid,qty,qty,book,valid,steps=3);assert label[0]==0 and event[0]==2;assert label[1]==0 and event[1]==1
 bid[:]=100.;bid[2]=99.5;label,event,reason,worst=label_grid(t,ask,bid,qty,qty,book,valid,steps=3);assert label[0]==1 and event[0]==2
 bid[:]=100.;label,event,reason,worst=label_grid(t,ask,bid,qty,qty,book,valid,steps=3);assert label[0]==2 and event[0]==4
 valid[2]=False;label,event,reason,worst=label_grid(t,ask,bid,qty,qty,book,valid,steps=3);assert label[0]==-1 and reason[0]=='path_missing_or_depth'
 valid[:]=True;bid[4]=100.4;label,event,reason,worst=label_grid(t,ask,bid,qty,qty,book,valid,steps=3);assert label[0]==-1 and reason[0]=='barrier_timeout_tie'
 book[1]=0;label,event,reason,worst=label_grid(t,ask,bid,qty,qty,book,valid,steps=3);assert label[0]==-1 and reason[0]=='entry_missing'
if __name__=='__main__':test_first_hit_missing_and_timeout();print('first sampled barrier, timeout tie, missing data and latency tests passed')
