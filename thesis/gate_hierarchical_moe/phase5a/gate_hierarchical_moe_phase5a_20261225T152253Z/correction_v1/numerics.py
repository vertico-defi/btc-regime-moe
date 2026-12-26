"""Pure correction reductions; no data access or model execution."""
import math
import numpy as np
SEEDS=(42,43,44);CONDITIONS=('X1','X1H');ARMS=('A','N');YEARS=(2023,2024,2025)
def annual(d,ci,ai):
 if d.ndim!=5 or d.shape[1:]!=(3,3,2,2) or not np.isfinite(d).all() or np.any(d<=-1):raise ValueError('bad annual axes or values')
 x=np.prod(1+d[:,:,:,ci,ai],axis=0)-1
 if x.shape!=(3,3):raise ValueError('missing seed axis')
 return x,float(math.fsum(float(q) for q in x.flat)/9)
def annual_reference(d,ci,ai):
 a=np.empty((3,3),dtype=np.float64)
 for i in range(3):
  for j in range(3):a[i,j]=math.prod(1.0+float(x) for x in d[:,i,j,ci,ai])-1
 return a
def sharpe(x,axis=0):
 mu=np.mean(x,axis=axis);sd=np.std(x,axis=axis,ddof=1)
 with np.errstate(divide='ignore',invalid='ignore'):q=np.sqrt(365)*mu/sd
 return np.where((sd>0)&(np.ptp(x,axis=axis)>0)&np.isfinite(q),q,np.nan)
def terms(s):
 a,n,ah,nh=(s[...,i,j] for i,j in ((0,0),(0,1),(1,0),(1,1)))
 d={'DH':nh-ah,'D0':n-a,'GN':nh-n,'GA':ah-a,'I':(nh-ah)-(n-a)};off=~np.eye(3,dtype=bool);return {p+'_'+g:(v.mean(axis=(-2,-1)) if g=='all' else v[...,off].mean(axis=-1)) for p,v in d.items() for g in ('all','off')}
def bootstrap(d,guard=lambda:True):
 if d.shape!=(1096,3,3,2,2) or d.dtype!=np.float64 or not np.isfinite(d).all():raise ValueError('daily cube')
 point=terms(sharpe(d));out=[]
 for L in (7,3,14):
  rng=np.random.default_rng(20261219);acc={k:[] for k in point}
  for batch in range(50):
   if not guard():raise RuntimeError('lost guard')
   selections=[];offset=0
   for n in (365,366,365):
    start=rng.integers(0,n-L+1,size=(100,(n+L-1)//L));idx=(start[:,:,None]+np.arange(L)).reshape(100,-1)[:,:n];selections.append(idx+offset);offset+=n
   sample=d[np.concatenate(selections,axis=1)];value=terms(sharpe(sample,axis=1))
   for k,v in value.items():acc[k].append(v)
  for name in point:
   data=np.concatenate(acc[name]);finite=data[np.isfinite(data)];bounds=np.quantile(finite,[.025,.975],method='linear') if finite.size else (np.nan,np.nan)
   out.append({'contrast':name,'block_days':L,'estimate':float(point[name]),'lower':float(bounds[0]),'upper':float(bounds[1]),'valid':int(finite.size),'undefined':int(data.size-finite.size),'conditional_on_finite':finite.size!=data.size})
 return out
