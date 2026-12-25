"""Gross annual and linked economics from daily returns and fine-grid extrema."""
import numpy as np
from inference4a import sharpe
TOL=2e-10

def economics(paths,extrema):
 if len(paths)!=len(extrema) or not paths:raise ValueError('missing annual accounts')
 arrays=[np.asarray(x,dtype=np.float64) for x in paths];ex=[np.asarray(x,dtype=np.float64) for x in extrema]
 shape=arrays[0].shape[:-1]
 for r,e in zip(arrays,ex):
  if r.shape[:-1]!=shape or e.shape!=shape+(5,) or not np.isfinite(r).all() or not np.isfinite(e).all() or np.any(r<=-1):raise ValueError('invalid annual account arrays')
  low,high,terminal,dd,turn=np.moveaxis(e,-1,0);wealth=np.cumprod(1+r,axis=-1)
  daily_dd=np.max(1-wealth/np.maximum(1,np.maximum.accumulate(wealth,axis=-1)),axis=-1)
  if (not np.allclose(wealth[...,-1],terminal,rtol=0,atol=TOL) or np.any(low<=0) or np.any(low>1+TOL) or np.any(high<1-TOL) or np.any(low>wealth.min(axis=-1)+TOL) or np.any(high<wealth.max(axis=-1)-TOL) or np.any(dd<0) or np.any(dd>=1) or np.any(dd>1-low/high+TOL) or np.any(dd+TOL<np.maximum(1-low,1-terminal/high)) or np.any(dd+TOL<daily_dd) or np.any(turn<0) or np.any(turn%2)):
   raise ValueError('annual accounting identity')
  if np.any((turn==0)&((np.max(np.abs(r),axis=-1)!=0)|(dd!=0)|(low!=1)|(high!=1))):raise ValueError('idle account inconsistent')
 r=np.concatenate(arrays,axis=-1);capital=np.ones(shape);peak=np.ones(shape);dd=np.zeros(shape);turn=np.zeros(shape)
 for e in ex:
  low,high,terminal,worst,turnover=np.moveaxis(e,-1,0)
  dd=np.maximum(dd,np.maximum(worst,1-capital*low/peak));peak=np.maximum(peak,capital*high);capital*=terminal;turn+=turnover
 wealth=np.cumprod(1+r,axis=-1);daily_dd=np.max(1-wealth/np.maximum(1,np.maximum.accumulate(wealth,axis=-1)),axis=-1)
 return {'gross_return':np.prod(1+r,axis=-1)-1,'sharpe':sharpe(r,axis=-1),'max_drawdown':dd,'daily_drawdown':daily_dd,'turnover':turn}
