"""Registered paired Phase 6A inference on already locked daily aggregates."""
import numpy as np
POLICIES=('G','GC','H','S','P')
PAIRS=(('P-G',4,0),('P-GC',4,1),('GC-G',1,0),('H-G',2,0),('S-G',3,0),('S-H',3,2),('P-S',4,3))
DAYS=(365,366,365)

def indices(rng,L):
 if L not in (7,3,14):raise ValueError('unregistered block')
 chunks=[];offset=0
 for n in DAYS:
  starts=rng.integers(0,n-L+1,size=(100,(n+L-1)//L));chunks.append((starts[...,None]+np.arange(L)).reshape(100,-1)[:,:n]+offset);offset+=n
 return np.concatenate(chunks,axis=1)

def sharpe(x,axis):
 x=np.asarray(x,dtype=np.float64);sd=np.std(x,axis=axis,ddof=1)
 with np.errstate(divide='ignore',invalid='ignore'):v=np.sqrt(365)*np.mean(x,axis=axis)/sd
 return np.where((sd>0)&(np.ptp(x,axis=axis)>0)&np.isfinite(v),v,np.nan)

def linked(daily,extrema):
 d=np.asarray(daily,dtype=np.float64);e=np.asarray(extrema,dtype=np.float64)
 if d.shape!=(1096,3,5) or e.shape!=(3,3,5,5) or not np.isfinite(d).all() or not np.isfinite(e).all() or np.any(d<=-1):raise ValueError('invalid linked account axes')
 cap=np.ones((3,5));peak=cap.copy();dd=np.zeros_like(cap);turn=np.zeros_like(cap);offset=0
 for j,n in enumerate(DAYS):
  row=e[j];lo,hi,end,inner,tr=np.moveaxis(row,-1,0)
  if np.any(np.abs(np.prod(1+d[offset:offset+n],axis=0)-end)>2e-10):raise ValueError('annual terminal reconciliation')
  dd=np.maximum.reduce((dd,inner,1-cap*lo/peak));peak=np.maximum(peak,cap*hi);cap*=end;turn+=tr;offset+=n
 gross=np.prod(1+d,axis=0)-1
 if np.any(abs(gross-(cap-1))>2e-10):raise ValueError('linked terminal reconciliation')
 return {'gross_return':gross,'sharpe':sharpe(d,0),'max_drawdown':dd,'turnover':turn}

def _effects(value):
 value=np.asarray(value,dtype=np.float64)
 if value.shape[-2:]!=(3,5):raise ValueError('invalid effect axes')
 out={}
 for name,a,b in PAIRS:
  delta=value[...,a]-value[...,b];out[name]=np.where(np.isfinite(delta).all(axis=-1),np.mean(delta,axis=-1),np.nan)
 identities=((out['P-G'],out['P-GC']+out['GC-G']),(out['P-G'],out['P-S']+out['S-G']),(out['S-G'],out['S-H']+out['H-G']))
 for left,right in identities:
  ok=np.isfinite(left)&np.isfinite(right)
  if np.any(abs(left[ok]-right[ok])>1e-10):raise ArithmeticError('paired contrast identity')
 return out

def inference(daily,loss_sums,counts,guard):
 d=np.asarray(daily);s=np.asarray(loss_sums);c=np.asarray(counts)
 if guard() is not True:raise RuntimeError('resource guard required')
 if d.shape!=(1096,3,5) or s.shape!=d.shape or c.shape!=(1096,3) or d.dtype!=np.float64 or s.dtype!=np.float64 or not np.isfinite(d).all() or not np.isfinite(s).all() or np.any(d<=-1) or np.any(c<0) or not np.all(c==np.floor(c)):raise ValueError('invalid statistical panel')
 point_sh=_effects(sharpe(d[None],axis=1));den=c.sum(axis=0)
 with np.errstate(divide='ignore',invalid='ignore'):point_ll=_effects(np.where(den[:,None]>0,s.sum(axis=0)/den[:,None],np.nan)[None])
 out=[]
 for L in (7,3,14):
  rng=np.random.default_rng(20261219);draws={(metric,name):[] for metric in ('sharpe','log_loss') for name,_,_ in PAIRS}
  for _ in range(50):
   if guard() is not True:raise RuntimeError('resource guard lost')
   ix=indices(rng,L);sh=_effects(sharpe(d[ix],axis=1));n=c[ix].sum(axis=1)
   with np.errstate(divide='ignore',invalid='ignore'):ll=_effects(np.where(n[:,:,None]>0,s[ix].sum(axis=1)/n[:,:,None],np.nan))
   for name,_,_ in PAIRS:draws['sharpe',name].extend(sh[name].tolist());draws['log_loss',name].extend(ll[name].tolist())
  for metric,points in (('sharpe',point_sh),('log_loss',point_ll)):
   for name,_,_ in PAIRS:
    a=np.asarray(draws[metric,name]);finite=a[np.isfinite(a)];p=float(points[name][0]) if np.isfinite(points[name][0]) else None;lo,hi=np.quantile(finite,[.025,.975],method='linear') if len(finite) else (np.nan,np.nan)
    out.append({'contrast':name,'metric':metric,'block_days':L,'estimate':p,'lower':float(lo) if np.isfinite(lo) else None,'upper':float(hi) if np.isfinite(hi) else None,'attempted':5000,'defined':len(finite),'missing':5000-len(finite),'reason':None if len(finite)==5000 else 'at least one seed has zero variance or no scored hits'})
 if len(out)!=42:raise ArithmeticError('interval inventory')
 return out
