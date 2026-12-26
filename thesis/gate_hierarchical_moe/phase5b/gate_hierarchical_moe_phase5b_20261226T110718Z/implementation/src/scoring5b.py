"""Prediction diagnostics on explicitly supplied, already released labels.

This module performs no label loading or artifact writes. The caller must enforce
the annual-account lock and select the protocol's scoring subset before calling.
"""
import numpy as np

def _ratio(n, d):
 return float(n / d) if d else None

def binary(probability, label):
 p=np.asarray(probability,dtype=np.float64); y=np.asarray(label)
 if p.ndim!=1 or y.shape!=p.shape or not np.isfinite(p).all() or np.any((p<0)|(p>1)) or not np.isin(y,[0,1]).all():
  raise ValueError('invalid binary scores or labels')
 y=y.astype(bool); positive=p>.5; call_long=p>=.55; call_short=p<=.45; called=call_long|call_short
 tp=int(np.count_nonzero(positive&y)); fp=int(np.count_nonzero(positive&~y)); fn=int(np.count_nonzero(~positive&y)); tn=int(np.count_nonzero(~positive&~y)); n=len(p)
 clipped=np.clip(p,1e-12,1-1e-12)
 bins=[]
 for i in range(10):
  mask=(p>=i/10)&((p<(i+1)/10) if i<9 else (p<=1))
  bins.append({'lower':i/10,'upper':(i+1)/10,'count':int(mask.sum()),'mean_probability':float(p[mask].mean()) if mask.any() else None,'observed_rate':float(y[mask].mean()) if mask.any() else None})
 return {'n':n,'log_loss':float(np.mean(-(y.astype(float)*np.log(clipped)+(~y).astype(float)*np.log1p(-clipped)))) if n else None,'brier':float(np.mean((p-y.astype(float))**2)) if n else None,'tp':tp,'fp':fp,'fn':fn,'tn':tn,'precision':_ratio(tp,tp+fp),'recall':_ratio(tp,tp+fn),'f1':_ratio(2*tp,2*tp+fp+fn),'accuracy':_ratio(tp+tn,n),'ties':int(np.count_nonzero(p==.5)),'calls':int(called.sum()),'abstentions':int((~called).sum()),'call_accuracy':_ratio(int(np.count_nonzero((call_long&y)|(call_short&~y))),int(called.sum())),'reliability':bins}

def breakout(probability, hit):
 p=np.asarray(probability,dtype=np.float64); y=np.asarray(hit)
 result=binary(p,y)
 positive=p>=.2; y=y.astype(bool)
 result['screen_confusion']={'tp':int(np.count_nonzero(positive&y)),'fp':int(np.count_nonzero(positive&~y)),'fn':int(np.count_nonzero(~positive&y)),'tn':int(np.count_nonzero(~positive&~y))}
 return result

def joint(breakout_probability, direction_probability, outcome):
 b=np.asarray(breakout_probability,dtype=np.float64); p=np.asarray(direction_probability,dtype=np.float64); y=np.asarray(outcome)
 if b.ndim!=1 or p.shape!=b.shape or y.shape!=b.shape or not np.isfinite(b).all() or not np.isfinite(p).all() or np.any((b<0)|(b>1)|(p<0)|(p>1)) or not np.isin(y,[0,1,2]).all():
  raise ValueError('invalid joint scores or labels')
 # outcome order is upper, lower, neither; unknown labels are never scored.
 q=np.column_stack((b*p,b*(1-p),1-b)); n=len(y)
 if not np.all(np.abs(q.sum(axis=1)-1)<=1e-12):raise ValueError('joint mass')
 if not n:return {'n':0,'log_loss':None,'brier':None}
 target=np.eye(3,dtype=np.float64)[y.astype(int)]
 return {'n':n,'log_loss':float(-np.log(np.clip(q[np.arange(n),y.astype(int)],1e-12,1)).mean()),'brier':float(np.square(q-target).sum(axis=1).mean())}
