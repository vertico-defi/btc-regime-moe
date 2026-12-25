"""Registered daily cube assembly and linked 2023--2025 economic metrics."""
from dataclasses import dataclass
import numpy as np
import paired5a
from keys5a import KEYS,SEEDS,CONDITIONS,ARMS

DATES=np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]').astype('U10')
PARTS=(slice(0,365),slice(365,731),slice(731,1096));TOL=2e-10
@dataclass(frozen=True)
class Annual:
 key:object;dates:np.ndarray;daily:np.ndarray;extrema:np.ndarray;origin:str

def assemble(records):
 expected=set(KEYS);daily=np.full((1096,3,3,2,2),np.nan);ext=np.full((3,3,3,2,2,5),np.nan)
 for r in records:
  if not isinstance(r,Annual) or r.key not in expected:raise ValueError('duplicate or foreign annual key')
  k=r.key;expected.remove(k);origin=k.source if k.inherited else '5a'
  if r.origin!=origin:raise ValueError('annual source mismatch')
  band=PARTS[k.fold-1];d=np.asarray(r.daily);v=np.asarray(r.extrema)
  if not np.array_equal(r.dates,DATES[band]) or d.dtype!=np.float64 or d.shape!=DATES[band].shape or v.dtype!=np.float64 or v.shape!=(5,) or not np.isfinite(d).all() or not np.isfinite(v).all() or np.any(d<=-1):raise ValueError('annual clock or values')
  lo,hi,end,dd,turn=v;wealth=np.r_[1.,np.cumprod(1+d)];dailydd=(1-wealth/np.maximum.accumulate(wealth)).max()
  if not(0<lo<=wealth.min()+TOL and hi>=wealth.max()-TOL and end>0 and abs(end-wealth[-1])<=TOL and 0<=dd<1 and dd<=1-lo/hi+TOL and dd+TOL>=max(dailydd,1-lo,1-end/hi) and turn>=0 and turn%2==0):raise ValueError('annual economic consistency')
  if turn==0 and (np.any(d) or dd!=0 or lo!=1 or hi!=1 or end!=1):raise ValueError('nonflat idle account')
  i=SEEDS.index(k.e);j=SEEDS.index(k.g);c=CONDITIONS.index(k.condition);a=ARMS.index(k.arm);daily[band,i,j,c,a]=d;ext[k.fold-1,i,j,c,a]=v
 if expected or not np.isfinite(daily).all() or not np.isfinite(ext).all():raise ValueError('incomplete annual inventory')
 return daily,ext

def economics(daily,ext):
 if daily.shape!=(1096,3,3,2,2) or ext.shape!=(3,3,3,2,2,5) or daily.dtype!=np.float64 or ext.dtype!=np.float64 or not np.isfinite(daily).all() or not np.isfinite(ext).all():raise ValueError('invalid linked arrays')
 peak=np.ones(daily.shape[1:]);capital=peak.copy();dd=np.zeros_like(peak)
 for row in ext:
  lo,hi,end,internal,_=np.moveaxis(row,-1,0);dd=np.maximum.reduce((dd,internal,1-capital*lo/peak));peak=np.maximum(peak,capital*hi);capital*=end
 gross=np.prod(1+daily,axis=0)-1
 if not np.allclose(gross,capital-1,atol=TOL,rtol=0):raise ValueError('linked terminal mismatch')
 return {'gross_return':gross,'sharpe':paired5a.sharpe(daily,0),'max_drawdown':dd,'turnover':ext[...,4].sum(axis=0)}
