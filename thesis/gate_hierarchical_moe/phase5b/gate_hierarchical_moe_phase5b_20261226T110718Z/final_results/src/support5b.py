"""Posterior-weighted evaluation support and preselected-state coverage."""
import numpy as np
def support(timestamp,y,q,active=None):
 t=np.asarray(timestamp);y=np.asarray(y);q=np.asarray(q,dtype=np.float64)
 if t.dtype!=np.int64 or t.ndim!=1 or y.shape!=t.shape or q.shape!=(len(t),6) or np.any(np.diff(t)<=0) or not np.isin(y,[0,1]).all() or not np.isfinite(q).all() or np.any((q<0)|(q>1)) or not np.all(np.abs(q.sum(1)-1)<=1e-12):raise ValueError('invalid posterior support data')
 if active is not None:
  active=np.asarray(active)
  if active.shape!=t.shape or active.dtype!=np.bool_:raise ValueError('invalid activation support')
 days,inv=np.unique(t//86400000,return_inverse=True);rows=[]
 for k in range(6):
  w=q[:,k].copy()
  if active is not None:w*=active
  mass=float(w.sum());sq=float(w@w);kish=mass*mass/sq if sq else 0.;upper=float(w[y==1].sum());lower=float(w[y==0].sum());active_days=int(np.count_nonzero(np.bincount(inv,weights=w,minlength=len(days))>=1))
  rows.append({'state':k,'mass':mass,'kish':kish,'upper_mass':upper,'lower_mass':lower,'unique_days':int(len(days)),'active_days':active_days,'supported':bool(mass>=100 and kish>=100 and upper>=20 and lower>=20 and active_days>=10)})
 return rows
def coverage(q,selection_supported,evaluation_supported=None):
 q=np.asarray(q,dtype=np.float64);selected=np.asarray(selection_supported)
 if q.ndim!=2 or q.shape[1]!=6 or selected.shape!=(6,) or selected.dtype!=np.bool_ or not np.isfinite(q).all() or np.any((q<0)|(q>1)) or not np.all(np.abs(q.sum(1)-1)<=1e-12):raise ValueError('invalid coverage data')
 n=len(q);out={'rows':n,'selection_mass_share':float(q[:,selected].sum()/n) if n else None}
 if evaluation_supported is not None:
  e=np.asarray(evaluation_supported)
  if e.shape!=(6,) or e.dtype!=np.bool_:raise ValueError('invalid evaluation support')
  out['selection_and_evaluation_mass_share']=float(q[:,selected&e].sum()/n) if n else None
 return out
