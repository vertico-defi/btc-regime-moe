"""Aggregate expert co-activity, directions and paired prediction-error diversity."""
import numpy as np

def correlate(x,y):
 x=np.asarray(x,dtype=np.float64);y=np.asarray(y,dtype=np.float64)
 if x.shape!=y.shape or x.ndim!=1:raise ValueError('invalid correlation axes')
 if len(x)<2:return {'value':None,'reason':'fewer_than_two_observations'}
 if np.ptp(x)==0 or np.ptp(y)==0:return {'value':None,'reason':'constant_series'}
 r=float(np.corrcoef(x,y)[0,1]);return {'value':r if np.isfinite(r) else None,'reason':None if np.isfinite(r) else 'nonfinite_correlation'}

def summary(timestamp,signals,heads,observed_hit,labels):
 t=np.asarray(timestamp,dtype=np.int64);s=np.asarray(signals,dtype=np.float64);h=np.asarray(heads,dtype=np.float64);hit=np.asarray(observed_hit,dtype=bool);y=np.asarray(labels,dtype=np.float64)
 if t.ndim!=1 or s.shape!=(len(t),6) or h.shape!=s.shape or hit.shape!=t.shape or y.shape!=t.shape or np.any(np.diff(t)<=0) or not np.isfinite(s).all() or not np.isfinite(h).all() or np.any((h<0)|(h>1)) or not np.isin(y[hit],[0.,1.]).all():raise ValueError('invalid diversity inputs')
 rows=[]
 for i in range(6):
  for j in range(i+1,6):
   active=(s[:,i]!=0)&(s[:,j]!=0);error=active&hit;a=h[active,i];b=h[active,j];signa=np.sign(a-.5);signb=np.sign(b-.5)
   rows.append({'left':i+1,'right':j+1,'joint_active_origins':int(active.sum()),'joint_active_dates':int(len(np.unique(t[active]//86400000))),'opposing_directions':int(np.count_nonzero(signa*signb<0)),'different_directions':int(np.count_nonzero(signa!=signb)),'probability_correlation':correlate(a,b),'paired_error_origins':int(error.sum()),'paired_error_correlation':correlate(h[error,i]-y[error],h[error,j]-y[error])})
 return rows
