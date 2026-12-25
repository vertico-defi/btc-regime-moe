"""Causal availability and training-only scaling primitives for Phase 4A."""
import numpy as np

MINUTE=60000

def common_mask(timestamps, eligible, midpoints, book_valid):
 """Use only the current and preceding 30 minute endpoints; never outcomes."""
 t=np.asarray(timestamps,dtype=np.int64); e=np.asarray(eligible,dtype=bool)
 m=np.asarray(midpoints,dtype=np.float64); b=np.asarray(book_valid,dtype=bool)
 n=len(t)
 if any(x.shape!=(n,) for x in (e,m,b)) or (n>1 and not np.all(np.diff(t)==MINUTE)):
  raise ValueError('expected one complete, ordered minute clock')
 good=np.isfinite(m)&(m>0)
 cumulative=np.r_[0,np.cumsum(~good,dtype=np.int64)]
 price=np.zeros(n,dtype=bool)
 if n>=31:price[30:]=(cumulative[31:]-cumulative[:-31])==0
 previous=np.r_[False,b[:-1]] if n else np.zeros(0,dtype=bool)
 common=e&price&b&previous
 return {'original_eligible':e,'valid_price_window':price,'valid_l1':b,'valid_previous_l1':previous,'common':common}

def fit_scaler(x,training_mask):
 x=np.asarray(x,dtype=np.float64); mask=np.asarray(training_mask,dtype=bool)
 if x.ndim!=2 or mask.shape!=(len(x),) or not mask.any() or not np.isfinite(x[mask]).all():raise ValueError('invalid training support')
 mu=x[mask].mean(axis=0);sd=x[mask].std(axis=0);const=sd==0
 return {'mean':mu,'sd':sd,'constant':const}

def transform(x,scaler):
 x=np.asarray(x,dtype=np.float64); mu=scaler['mean'];sd=scaler['sd'];const=scaler['constant']
 if x.ndim!=2 or x.shape[1]!=len(mu) or not np.isfinite(x).all():raise ValueError('invalid feature values')
 out=(x-mu)/np.where(const,1.,sd);out[:,const]=0.
 return out
