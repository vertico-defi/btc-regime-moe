"""Frozen four-expert dense routing and ten conditional streams."""
import numpy as np,torch
from mixture import aggregate,vote_groups
ARMS=('E1','E2','E3','E4','F','K','A','N','S','U')

def weights(model,h,batch=32768):
 h=np.asarray(h,dtype=np.float64)
 if h.ndim!=2 or h.shape[1]!=5 or not np.isfinite(h).all():raise ValueError('invalid gate context')
 model.eval();out=[]
 with torch.no_grad():
  for i in range(0,len(h),batch):out.append(torch.softmax(model(torch.from_numpy(np.ascontiguousarray(h[i:i+batch]))),dim=1).numpy())
 return np.concatenate(out) if out else np.empty((0,4),dtype=np.float64)

def streams(bank,single,baseline,wa,wn,wk):
 p=np.asarray(bank,dtype=np.float64);single=np.asarray(single,dtype=np.float64);baseline=np.asarray(baseline,dtype=np.float64);wa=np.asarray(wa,dtype=np.float64);wn=np.asarray(wn,dtype=np.float64);wk=np.asarray(wk,dtype=np.float64)
 if p.ndim!=2 or p.shape[1]!=4 or single.shape!=(len(p),) or baseline.shape!=(len(p),) or wa.shape!=p.shape or wn.shape!=p.shape or wk.shape!=(4,):raise ValueError('invalid stream shapes')
 b=np.ones(len(p));uniform=np.full_like(p,.25);constant=np.broadcast_to(wk,p.shape);f,_=aggregate(p,uniform,b);k,_=aggregate(p,constant,b);a,_=aggregate(p,wa,b);n,_=aggregate(p,wn,b)
 if not all(np.isfinite(z).all() and ((0<=z)&(z<=1)).all() for z in (single,baseline)):raise ValueError('invalid standalone forecasts')
 result={f'E{i+1}':p[:,i].copy() for i in range(4)};result.update(F=f,K=k,A=a,N=n,S=single,U=baseline);groups,ties=vote_groups(p)
 if not set(result)==set(ARMS):raise AssertionError('missing arms')
 return result,groups,ties
