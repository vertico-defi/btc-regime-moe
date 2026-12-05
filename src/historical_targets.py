"""Direct midpoint targets with strict time alignment and complete Gate paths."""
import numpy as np
import pandas as pd
from study import STEP

def midpoint_target(times,midpoint,valid,horizon_steps):
 if horizon_steps<1:raise ValueError('horizon_steps must be positive')
 t=np.asarray(times,dtype='int64');p=np.asarray(midpoint,dtype='float64');v=np.asarray(valid,dtype=bool)
 if len(t)!=len(p) or len(t)!=len(v) or np.any(np.diff(t)<=0):raise ValueError('expected aligned, strictly increasing grid')
 end_time=t+horizon_steps*STEP;ix=np.searchsorted(t,end_time);inrange=ix<len(t);safe=np.minimum(ix,len(t)-1);idx=np.arange(len(t));bad=np.r_[0,np.cumsum(~v | np.r_[False,np.diff(t)!=STEP])];ok=inrange&(t[safe]==end_time)&((safe-idx)==horizon_steps)&((bad[safe+1]-bad[idx])==0)&np.isfinite(p)&np.isfinite(p[safe]);target=np.where(ok,p[safe],np.nan);return target,ok

def split_masks(times,end_times,eligible,validation_start,evaluation_start,evaluation_end):
 t=np.asarray(times,dtype='int64');end=np.asarray(end_times,dtype='int64');e=np.asarray(eligible,dtype=bool);to_us=lambda x:pd.Timestamp(x,tz='UTC').value//1000;a,b,c=map(to_us,(validation_start,evaluation_start,evaluation_end))
 if not a<b<c:raise ValueError('chronological cutoffs required')
 return e&(t<a)&(end<a),e&(t>=a)&(t<b)&(end<b),e&(t>=b)&(t<c)&(end<c)

def conservative_net_long(entry_ask,exit_bid,entry_qty,exit_qty,size_btc=.001,fee_per_side=.0005):
 """Fixed size top-of-book mark, excluding insufficient displayed depth."""
 a=np.asarray(entry_ask,float);b=np.asarray(exit_bid,float);aq=np.asarray(entry_qty,float);bq=np.asarray(exit_qty,float);ok=np.isfinite(a)&np.isfinite(b)&(a>0)&(b>0)&(aq>=size_btc)&(bq>=size_btc);net=np.where(ok,(b*(1-fee_per_side)-a*(1+fee_per_side))/(a*(1+fee_per_side)),np.nan);return net,ok
