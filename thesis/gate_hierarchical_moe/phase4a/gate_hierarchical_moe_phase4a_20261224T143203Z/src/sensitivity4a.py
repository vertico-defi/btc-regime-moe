"""Annual, seed and leave-one-year-out point estimates for all contrasts."""
import numpy as np
from inference4a import all_contrasts,INDEX,sharpe

SLICES=((0,365),(365,731),(731,1096))
def _seed_values(s,terms):
 parts=[coef*s[:,INDEX[key]] for key,coef in terms.items()]
 return np.sum(np.stack(parts),axis=0)
def _value(x):
 x=np.asarray(x);return float(np.mean(x)) if np.isfinite(x).all() else None

def summarize(daily):
 x=np.asarray(daily,dtype=np.float64)
 if x.shape!=(1096,3,22):raise ValueError('invalid sensitivity matrix')
 linked=sharpe(x,axis=0);annual=[sharpe(x[a:b],axis=0) for a,b in SLICES];omit=[sharpe(np.concatenate([x[a:b] for j,(a,b) in enumerate(SLICES) if j!=i]),axis=0) for i in range(3)]
 out=[]
 for (screen,name),terms in all_contrasts().items():
  seed=_seed_values(linked,terms)
  out.append({'screen':screen,'contrast':name,'linked':_value(seed),'seed_42':float(seed[0]) if np.isfinite(seed[0]) else None,'seed_43':float(seed[1]) if np.isfinite(seed[1]) else None,'seed_44':float(seed[2]) if np.isfinite(seed[2]) else None,**{f'year_{2023+i}':_value(_seed_values(annual[i],terms)) for i in range(3)},**{f'omit_{2023+i}':_value(_seed_values(omit[i],terms)) for i in range(3)}})
 if len(out)!=44:raise AssertionError('sensitivity count')
 return out
