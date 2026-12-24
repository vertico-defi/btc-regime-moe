"""Paired calendar-block Sharpe inference for the frozen Phase 4A registry."""
import math
import numpy as np
from registry4a import CONDITIONS,ARMS,SCREENS,canonical,contrasts,canonical_contrast

LENGTHS=(365,366,365)
KEYS=tuple(dict.fromkeys(canonical(c,a,s) for c in CONDITIONS for a in ARMS for s in SCREENS))
INDEX={k:i for i,k in enumerate(KEYS)}

def sharpe(x,axis=0):
 x=np.asarray(x,dtype=np.float64)
 if x.shape[axis]<2:raise ValueError('at least two daily observations required')
 with np.errstate(divide='ignore',invalid='ignore'):
  m=np.mean(x,axis=axis);sd=np.std(x,axis=axis,ddof=1);out=np.sqrt(365)*m/sd
 return np.where(np.isfinite(m)&np.isfinite(sd)&(sd>0)&(np.ptp(x,axis=axis)>0),out,np.nan)

def _contrast(sharpes,terms):
 result=None
 for key,coef in terms.items():
  part=sharpes[...,INDEX[key]]*coef
  result=part if result is None else result+part
 if result is None:raise ValueError('empty canonical contrast')
 return np.mean(result,axis=-1)

def all_contrasts():
 return {(s,name):canonical_contrast(terms) for s in SCREENS for name,terms in contrasts(s).items()}

def infer(daily,draws=5000,batch=100):
 x=np.asarray(daily,dtype=np.float64)
 if x.shape!=(sum(LENGTHS),3,len(KEYS)) or draws<=0 or batch<=0 or draws%batch:raise ValueError('invalid daily matrix or bootstrap geometry')
 registry=all_contrasts();point=sharpe(x,axis=0);est={k:float(_contrast(point,v)) for k,v in registry.items()};results=[]
 starts=np.cumsum([0,*LENGTHS[:-1]])
 for width in (7,3,14):
  rng=np.random.default_rng(20261219);samples={k:[] for k in registry}
  for _ in range(draws//batch):
   indices=[]
   for off,n in zip(starts,LENGTHS):
    groups=rng.integers(0,n-width+1,size=(batch,math.ceil(n/width)))
    indices.append(off+(groups[:,:,None]+np.arange(width)).reshape(batch,-1)[:,:n])
   selected=x[np.concatenate(indices,axis=1)];values=sharpe(selected,axis=1)
   for key,terms in registry.items():samples[key].append(_contrast(values,terms))
  for key in registry:
   v=np.concatenate(samples[key]);finite=v[np.isfinite(v)];limits=np.quantile(finite,[.025,.975],method='linear') if len(finite) else [np.nan,np.nan]
   results.append({'screen':key[0],'contrast':key[1],'block_days':width,'estimate':est[key] if np.isfinite(est[key]) else None,'lower':float(limits[0]) if np.isfinite(limits[0]) else None,'upper':float(limits[1]) if np.isfinite(limits[1]) else None,'valid':len(finite),'undefined':draws-len(finite),'conditional_on_finite':len(finite)!=draws})
 if len(results)!=132:raise AssertionError('interval registry count')
 return results
