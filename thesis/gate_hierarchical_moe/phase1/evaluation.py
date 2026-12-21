"""Deterministic metrics and paired calendar-block uncertainty for Phase 1."""
import numpy as np

def sharpe(x):
 x=np.asarray(x,float)
 if len(x)<2 or not np.isfinite(x).all():return float('nan')
 sd=x.std(ddof=1)
 return float(np.sqrt(365)*x.mean()/sd) if sd>0 else float('nan')

def paired_block(daily_a,daily_b,draws=5000,block=7,seed=20261218):
 """Inputs [fold][day, seed]. Same sampled indices for arms and seeds."""
 rng=np.random.default_rng(seed);pairs=[]
 for a,b in zip(daily_a,daily_b):
  a,b=np.asarray(a,float),np.asarray(b,float)
  if a.shape!=b.shape or a.ndim!=2 or len(a)<block:raise ValueError('invalid aligned fold')
  if not np.isfinite(a).all() or not np.isfinite(b).all():raise ValueError('missing days require explicit run segmentation')
  pairs.append((a,b))
 if not pairs:raise ValueError('no folds')
 seed_count=pairs[0][0].shape[1]
 if any(a.shape[1]!=seed_count for a,b in pairs):raise ValueError('seed mismatch')
 def statistic(groups):
  delta=[sharpe(np.concatenate([a[:,s] for a,b in groups]))-sharpe(np.concatenate([b[:,s] for a,b in groups])) for s in range(seed_count)]
  return float(np.mean(delta)) if np.isfinite(delta).all() else float('nan')
 point=statistic(pairs);samples=[]
 for _ in range(draws):
  res=[]
  for a,b in pairs:
   idx=np.concatenate([np.arange(j,j+block) for j in rng.integers(0,len(a)-block+1,size=int(np.ceil(len(a)/block)))])[:len(a)]
   res.append((a[idx],b[idx]))
  samples.append(statistic(res))
 samples=np.asarray(samples);ok=np.isfinite(samples)
 return {'estimate':point,'lower':float(np.quantile(samples[ok],.025)) if ok.any() else None,'upper':float(np.quantile(samples[ok],.975)) if ok.any() else None,'valid':int(ok.sum()),'undefined':int((~ok).sum()),'draws':draws,'conditional':bool((~ok).any())}

def class_metrics(y,p):
 y=np.asarray(y,dtype=int);p=np.asarray(p,dtype=float)
 if p.shape!=(len(y),3) or not np.all(np.isfinite(p)) or not np.allclose(p.sum(1),1) or np.any((p<0)|(p>1)):raise ValueError('invalid probabilities')
 if not len(y):return {'n':0,'log_loss':None,'brier':None}
 return {'n':len(y),'log_loss':float(-np.log(np.clip(p[np.arange(len(y)),y],1e-15,1)).mean()),'brier':float(((p-np.eye(3)[y])**2).sum(1).mean())}
