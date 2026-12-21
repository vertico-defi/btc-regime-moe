"""Frozen Phase 2 conditional probability streams; no outcomes or trade states."""
import numpy as np
import torch
from gates import make_gate
from signals import joint
ARMS=('T','M','F','K','A','N','A0','N0','U')

def group_ids(h,pt,pm):
 h=np.asarray(h,dtype=np.float64);pt=np.asarray(pt,dtype=np.float64);pm=np.asarray(pm,dtype=np.float64)
 if h.shape!=(len(pt),5) or pm.shape!=pt.shape or not np.isin(h[:,3],[0.,1.]).all() or not np.isin(h[:,4],[0.,1.]).all():raise ValueError('invalid group inputs')
 active=h[:,3]==1;prod=(pt-.5)*(pm-.5)
 return np.where(~active,0,np.where(prod<0,1,np.where(prod>0,2,3))).astype(np.int8)

def pool(arm,pt,pm,pu,weight=None):
 pt=np.asarray(pt,dtype=np.float64);pm=np.asarray(pm,dtype=np.float64);pu=np.asarray(pu,dtype=np.float64)
 if arm not in ARMS or pt.ndim!=1 or pm.shape!=pt.shape or pu.shape!=pt.shape or not all(np.isfinite(v).all() and ((0<=v)&(v<=1)).all() for v in (pt,pm,pu)):raise ValueError('invalid conditional forecasts')
 if arm=='T':return pt.copy()
 if arm=='M':return pm.copy()
 if arm=='U':return pu.copy()
 if arm=='F':return .5*pt+.5*pm
 a=np.asarray(weight,dtype=np.float64)
 if a.ndim==0:a=np.full(len(pt),float(a))
 if a.shape!=pt.shape or not np.isfinite(a).all() or ((a<0)|(a>1)).any():raise ValueError('invalid gate weights')
 second=np.full(len(pt),.5) if arm in ('A0','N0') else pm
 return a*pt+(1-a)*second

def infer_gate(h,architecture,seed,weights,batch_size=32768):
 h=np.asarray(h,dtype=np.float64)
 if h.ndim!=2 or h.shape[1]!=5 or not np.isfinite(h).all():raise ValueError('invalid context')
 model=make_gate(architecture,seed);state={k:torch.tensor(v,dtype=torch.float64) for k,v in weights.items()};model.load_state_dict(state,strict=True);model.eval();result=[]
 with torch.no_grad():
  for i in range(0,len(h),batch_size):result.append(model(torch.from_numpy(np.ascontiguousarray(h[i:i+batch_size]))).numpy().reshape(-1))
 return np.concatenate(result) if result else np.empty(0,dtype=np.float64)

def verify_joint(b,p):
 q=joint(b,p)
 if q.shape!=(len(p),3) or not np.allclose(q.sum(axis=1),1.,rtol=0,atol=1e-12) or (q<0).any():raise ValueError('invalid joint distribution')
 return q
