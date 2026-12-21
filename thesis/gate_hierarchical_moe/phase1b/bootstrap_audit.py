"""Paired calendar-block Sharpe reconciliation using identical seed/day draws."""
from pathlib import Path
import json,numpy as np,pandas as pd
P=Path(__file__).resolve().parent;x=pd.read_csv(P/'results/daily_cash_reconciled.csv');results=[]
for mode in ('calibrated','raw'):
 for block in (3,7,14,28):
  groups=[]
  for fold in (1,2,3):
   def load(arm):
    z=x[(x.fold==fold)&(x.arm==arm)&(x.replay==mode)].pivot(index='date',columns='seed',values='daily_return').sort_index();assert list(z.columns)==[42,43,44] and not z.isna().any().any();dates=pd.to_datetime(z.index);assert (np.diff(dates.values).astype('timedelta64[D]').astype(int)==1).all();return z
   a,b=load(6),load(5);assert a.index.equals(b.index);groups.append((a.to_numpy(),b.to_numpy()))
  def stat(a):
   s=a.std(axis=-2,ddof=1);return np.sqrt(365)*a.mean(axis=-2)/s
  orig_a=np.concatenate([a for a,b in groups]);orig_b=np.concatenate([b for a,b in groups]);pair=stat(orig_a)-stat(orig_b);point=pair.mean();rng=np.random.default_rng(20261218);samples=[]
  for start in range(0,5000,100):
   aa=[];bb=[]
   for a,b in groups:
    n=len(a);starts=rng.integers(0,n-block+1,size=(100,(n+block-1)//block));indices=(starts[:,:,None]+np.arange(block)).reshape(100,-1)[:,:n];aa.append(a[indices]);bb.append(b[indices])
   sa=stat(np.concatenate(aa,axis=1));sb=stat(np.concatenate(bb,axis=1));samples.extend(np.mean(sa-sb,axis=1))
  s=np.asarray(samples);ok=np.isfinite(s);results.append(dict(replay=mode,block=block,estimate=point,lower=np.quantile(s[ok],.025),upper=np.quantile(s[ok],.975),valid=int(ok.sum()),undefined=int((~ok).sum()),seed42=pair[0],seed43=pair[1],seed44=pair[2],days=len(orig_a)));print('BOOTSTRAP',mode,block,results[-1],flush=True)
pd.DataFrame(results).to_csv(P/'results/phase1_paired_bootstrap.csv',index=False)
