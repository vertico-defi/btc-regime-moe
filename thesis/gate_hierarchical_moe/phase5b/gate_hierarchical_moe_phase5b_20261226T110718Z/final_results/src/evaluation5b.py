"""Pure Phase 5B annual, linked and paired-inference calculations."""
import numpy as np
from models5b import POLICIES
DAYS=(365,366,365);PARTS=(slice(0,365),slice(365,731),slice(731,1096));CONTRASTS=(('SH01','K6','S'),('SH02','F6','S'),('SH03','K6','F6'),('SH04','ACT6','F6'),('SH05','F6','Z6'),('SH06','Z6','F4'),('SH07','F6','F4'),('SH08','K6','K4'),('SH09','F4','OP'),('SH10','F6','OL'))
def validate(dates,daily,extrema,selected):
 dates=np.asarray(dates);daily=np.asarray(daily);extrema=np.asarray(extrema);selected=np.asarray(selected)
 if daily.shape!=(1096,3,14) or extrema.shape!=(3,3,14,5) or daily.dtype!=np.float64 or extrema.dtype!=np.float64 or selected.shape!=(3,) or not np.issubdtype(selected.dtype,np.integer) or np.any((selected<0)|(selected>=6)) or not np.array_equal(dates.astype(str),np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]').astype(str)) or not np.isfinite(daily).all() or np.any(daily<=-1) or not np.isfinite(extrema).all():raise ValueError('invalid canonical axes or values')
 for y,band in enumerate(PARTS):
  terminal=np.prod(1+daily[band],axis=0);err=np.abs(terminal-extrema[y,:,:,2])
  if np.max(err)>2e-10:raise ValueError('annual terminal mismatch')
 return True
def annual_returns(d):
 d=np.asarray(d,dtype=np.float64)
 if d.ndim!=3 or d.shape[1:]!=(3,14) or not np.isfinite(d).all() or np.any(d<=-1):raise ValueError('invalid annual panel')
 out=np.prod(1+d,axis=0)-1
 if out.shape!=(3,14):raise ValueError('annual seed or policy axis lost')
 return out
def alias(daily,extrema,selected):
 d=np.empty((1096,3));e=np.empty((3,3,5))
 for y,band in enumerate(PARTS):d[band]=daily[band,:,selected[y]];e[y]=extrema[y,:,selected[y],:]
 return d,e
def sharpe(x,axis=0):
 sd=np.std(x,axis=axis,ddof=1)
 with np.errstate(divide='ignore',invalid='ignore'):q=np.sqrt(365.)*np.mean(x,axis=axis)/sd
 return np.where((sd>0)&(np.ptp(x,axis=axis)>0)&np.isfinite(q),q,np.nan)
def linked(daily,extrema):
 if daily.ndim!=3 or daily.shape[0]!=1096 or extrema.shape!=(3,)+daily.shape[1:]+(5,):raise ValueError('invalid linked panel')
 cap=np.ones(daily.shape[1:]);peak=cap.copy();dd=np.zeros_like(cap);turn=np.zeros_like(cap)
 for row in extrema:
  lo,hi,end,inner,tr=np.moveaxis(row,-1,0);dd=np.maximum.reduce((dd,inner,1-cap*lo/peak));peak=np.maximum(peak,cap*hi);cap*=end;turn+=tr
 gross=np.prod(1+daily,axis=0)-1
 if not np.allclose(gross,cap-1,rtol=0,atol=2e-10):raise ValueError('linked terminal mismatch')
 return {'gross_return':gross,'sharpe':sharpe(daily),'max_drawdown':dd,'turnover':turn}
def sample_indices(rng,L):
 if L not in (7,3,14):raise ValueError('unregistered block')
 parts=[];offset=0
 for n in DAYS:
  starts=rng.integers(0,n-L+1,size=(100,(n+L-1)//L));parts.append((starts[...,None]+np.arange(L)).reshape(100,-1)[:,:n]+offset);offset+=n
 return np.concatenate(parts,axis=1)
def contrasts(sh):
 # sh axes [..., e, 15 policies], last entry is S.
 if sh.shape[-2:]!=(3,15):raise ValueError('invalid contrast axes')
 idx={p:i for i,p in enumerate(POLICIES+('S',))};out={}
 for name,left,right in CONTRASTS:
  delta=sh[...,idx[left]]-sh[...,idx[right]];out[name]=np.where(np.isfinite(delta).all(axis=-1),delta.mean(axis=-1),np.nan)
 if np.any(np.isfinite(out['SH07'])&np.isfinite(out['SH05'])&np.isfinite(out['SH06'])&(np.abs(out['SH07']-out['SH05']-out['SH06'])>1e-10)):raise ArithmeticError('decomposition mismatch')
 return out
def ll01(sums,counts):
 sums=np.asarray(sums);counts=np.asarray(counts)
 if sums.shape[-1]!=3 or counts.shape!=sums.shape or np.any(counts<0) or not np.isfinite(sums).all() or not np.isfinite(counts).all():raise ValueError('invalid LL01 sufficient statistics')
 with np.errstate(divide='ignore',invalid='ignore'):v=sums/counts
 return np.where((counts>0).all(axis=-1),np.mean(v,axis=-1),np.nan)
def inference(daily,extrema,selected,loss_sum,loss_count,guard=lambda:True):
 daily=np.asarray(daily);extrema=np.asarray(extrema);selected=np.asarray(selected);loss_sum=np.asarray(loss_sum);loss_count=np.asarray(loss_count)
 if daily.shape!=(1096,3,14) or daily.dtype!=np.float64 or extrema.shape!=(3,3,14,5) or extrema.dtype!=np.float64 or selected.shape!=(3,) or not np.issubdtype(selected.dtype,np.integer) or np.any((selected<0)|(selected>=6)) or loss_sum.shape!=(1096,3) or loss_count.shape!=(1096,3) or not np.isfinite(daily).all() or np.any(daily<=-1) or not np.isfinite(extrema).all() or not np.isfinite(loss_sum).all() or not np.isfinite(loss_count).all() or np.any(loss_count<0) or not np.all(loss_count==np.floor(loss_count)):raise ValueError('inference input axes or values')
 sd,se=alias(daily,extrema,selected);panel=np.concatenate((daily,sd[:,:,None]),axis=2);points=contrasts(sharpe(panel));points['LL01']=ll01(loss_sum.sum(axis=0),loss_count.sum(axis=0));results=[]
 for L in (7,3,14):
  rng=np.random.default_rng(20261219);draws={name:[] for name in points}
  for _ in range(50):
   if not guard():raise RuntimeError('lost resource guard')
   idx=sample_indices(rng,L);terms=contrasts(sharpe(panel[idx],axis=1));terms['LL01']=ll01(loss_sum[idx].sum(axis=1),loss_count[idx].sum(axis=1))
   for name,v in terms.items():draws[name].append(v)
  for name,point in points.items():
   x=np.concatenate(draws[name]);finite=x[np.isfinite(x)];limits=np.quantile(finite,[.025,.975],method='linear') if finite.size else (np.nan,np.nan)
   asnum=lambda v:float(v) if np.isfinite(v) else None
   results.append({'contrast':name,'block_days':L,'estimate':asnum(point),'lower':asnum(limits[0]),'upper':asnum(limits[1]),'valid':int(finite.size),'undefined':int(len(x)-finite.size),'conditional_on_finite':finite.size!=len(x)})
 return results
