"""Per-head prediction and raw-call ablations; never creates account ledgers."""
import numpy as np

def calls(b,p):
 b=np.asarray(b,dtype=np.float64);p=np.asarray(p,dtype=np.float64)
 if b.shape!=p.shape or not np.isfinite(b).all() or not np.isfinite(p).all() or np.any((b<0)|(b>1)|(p<0)|(p>1)):raise ValueError('invalid ablation probabilities')
 return np.where((b>=.2)&(p>=.55),1,np.where((b>=.2)&(p<=.45),-1,0)).astype(np.int8)

def mixture(heads,alpha):
 h=np.asarray(heads,dtype=np.float64)
 if h.ndim!=2 or h.shape[1]!=6 or not np.isfinite(h).all() or np.any((h<0)|(h>1)) or not 0<=alpha<=1:raise ValueError('invalid head probabilities')
 p=.5+np.sum(h-.5,axis=1)/6.
 if alpha==0:return np.full(len(h),.5)
 if alpha==1:return p
 return .5+alpha*(p-.5)

def ablate(heads,alpha,breakout,available,hit_mask,labels,replacement=None,timestamp=None):
 h=np.asarray(heads,dtype=np.float64);b=np.asarray(breakout,dtype=np.float64);avail=np.asarray(available,dtype=bool);mask=np.asarray(hit_mask,dtype=bool);y=np.asarray(labels,dtype=np.float64)
 if h.ndim!=2 or h.shape[1]!=6 or any(x.shape!=(len(h),) for x in (b,avail,mask,y)) or not np.isin(y[mask],[0.,1.]).all():raise ValueError('invalid ablation axes')
 timestamp=np.asarray(timestamp,dtype=np.int64) if timestamp is not None else None
 if timestamp is not None and (timestamp.shape!=(len(h),) or np.any(np.diff(timestamp)<=0)):raise ValueError('invalid ablation dates')
 replacement=np.full_like(h,.5) if replacement is None else np.asarray(replacement,dtype=np.float64)
 if replacement.shape!=h.shape or not np.isfinite(replacement).all() or np.any((replacement<0)|(replacement>1)):raise ValueError('invalid ablation replacement')
 p=mixture(h,alpha);original=calls(b,p);contributions=alpha*(h-.5)/6.
 if np.any(abs(contributions.sum(axis=1)-(p-.5))>1e-12):raise ArithmeticError('head contribution identity')
 def loss(pred):
  q=np.clip(pred[mask],1e-12,1-1e-12);return -(y[mask]*np.log(q)+(1-y[mask])*np.log1p(-q))
 orig_loss=loss(p);results=[]
 for j in range(6):
  altered=h.copy();altered[:,j]=replacement[:,j];counter=mixture(altered,alpha);alternative=calls(b,counter);enabled=(original!=0)&(alternative==0);veto=(original==0)&(alternative!=0);flip=(original*alternative)==-1;unchanged=original==alternative
  changed=~unchanged;day_counts=np.unique(timestamp[changed]//86400000,return_counts=True)[1] if timestamp is not None else np.array([],dtype=np.int64);ordered=np.sort(day_counts)[::-1];
  results.append({'changed_dates':int(len(day_counts)) if timestamp is not None else None,'changed_top_date_fraction':float(ordered[0]/changed.sum()) if len(day_counts) else None,'expert':j+1,'origins':len(h),'screened':int(np.count_nonzero(b>=.2)),'scored_hits':int(mask.sum()),'mean_probability_difference':float(np.mean(p-counter)) if len(h) else None,'paired_log_loss_difference_sum':float(np.sum(orig_loss-loss(counter))),'entries_enabled':int(enabled.sum()),'calls_vetoed':int(veto.sum()),'flips':int(flip.sum()),'unchanged':int(unchanged.sum()),'changed_when_original_available':int(np.count_nonzero((~unchanged)&avail)),'available_origins':int(avail.sum())})
 return results
