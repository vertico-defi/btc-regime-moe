"""Registered paired Sharpe contrasts on the fixed 2023--2025 daily clock."""
import numpy as np
YEARS=(365,366,365);OFF=~np.eye(3,dtype=bool)
NAMES=tuple(f'{x}_{g}' for x in ('DH','D0','GN','GA','I') for g in ('all','off'))
def sharpe(x,axis):
 sd=x.std(axis=axis,ddof=1)
 with np.errstate(divide='ignore',invalid='ignore'):v=np.sqrt(365.)*x.mean(axis=axis)/sd
 return np.where((sd>0)&(np.ptp(x,axis=axis)>0)&np.isfinite(v),v,np.nan)
def contrasts(s):
 A,N,AH,NH=(s[...,i,j] for i,j in ((0,0),(0,1),(1,0),(1,1)))
 terms=(NH-AH,N-A,NH-N,AH-A,(NH-AH)-(N-A));return np.stack([r for v in terms for r in (v.mean(axis=(-2,-1)),v[...,OFF].mean(axis=-1))],axis=-1)
def sample_indices(rng,L):
 parts=[];off=0
 for n in YEARS:
  a=rng.integers(0,n-L+1,size=(100,(n+L-1)//L));idx=(a[...,None]+np.arange(L)).reshape(100,-1)[:,:n];parts.append(off+idx);off+=n
 return np.concatenate(parts,axis=1)

def summarize(x):
 x=np.asarray(x)
 if x.shape!=(1096,3,3,2,2) or x.dtype!=np.float64 or not np.isfinite(x).all():raise ValueError('invalid registered daily cube')
 point=contrasts(sharpe(x,0));out=[]
 def number(v):return float(v) if np.isfinite(v) else None
 for L in (7,3,14):
  rng=np.random.default_rng(20261219);groups=[]
  for _ in range(50):groups.append(contrasts(sharpe(x[sample_indices(rng,L)],1)))
  draws=np.concatenate(groups)
  for j,name in enumerate(NAMES):
   values=draws[:,j];finite=values[np.isfinite(values)]
   low,high=np.quantile(finite,[.025,.975],method='linear') if len(finite) else (np.nan,np.nan)
   out.append({'contrast':name,'block_days':L,'estimate':number(point[j]),'lower':number(low),'upper':number(high),'valid':len(finite),'undefined':5000-len(finite),'conditional_on_finite':len(finite)!=5000})
 return out

def infer(x):
 # The prior control is mandatory for the real, complete cube.
 out=summarize(x)
 checked=control(np.ascontiguousarray(x[:,:,:,0,:]))
 for row in out:
  if row['contrast']=='D0_off':
   expected=checked[str(row['block_days'])]
   if row['valid']!=expected['valid'] or not np.allclose([row['estimate'],row['lower'],row['upper']],[expected['estimate'],expected['lower'],expected['upper']],atol=1e-10,rtol=0):raise ValueError('complete cube control mismatch')
 return out
def control(x):
 x=np.asarray(x)
 if x.shape!=(1096,3,3,2) or x.dtype!=np.float64 or not np.isfinite(x).all():raise ValueError('invalid X1 control cube')
 s=sharpe(x,0);point=(s[...,1]-s[...,0])[OFF].mean();out={}
 expected={7:(-.09976192177498784,-.26998131422408644,.06060255098440218),3:(-.09976192177498784,-.26095558866443935,.061958200131458835),14:(-.09976192177498784,-.27890115383495473,.04977474018745381)}
 for L in (7,3,14):
  rng=np.random.default_rng(20261219);draw=[]
  for _ in range(50):
   s=sharpe(x[sample_indices(rng,L)],1);draw.append((s[...,1]-s[...,0])[...,OFF].mean(axis=-1))
  values=np.concatenate(draw);finite=values[np.isfinite(values)];low,high=np.quantile(finite,[.025,.975],method='linear')
  if len(finite)!=5000 or not np.allclose((point,low,high),expected[L],rtol=0,atol=1e-10):raise ValueError('registered 4B control mismatch at block '+str(L))
  out[str(L)]={'estimate':float(point),'lower':float(low),'upper':float(high),'valid':len(finite)}
 return out
