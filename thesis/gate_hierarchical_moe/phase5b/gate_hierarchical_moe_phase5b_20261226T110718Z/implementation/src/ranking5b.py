"""Pre-E state-weighted expert ranking on registered B windows only."""
import hashlib,json
import numpy as np
import training5b

def rank(fold,t,F,y,signals,clock,q,window):
 if fold not in (1,2,3) or window not in ('short','broad'):raise ValueError('invalid ranking scope')
 t=np.asarray(t);F=np.asarray(F);y=np.asarray(y);signals=np.asarray(signals);clock=np.asarray(clock);q=np.asarray(q)
 if t.dtype!=np.int64 or t.ndim!=1 or not len(t) or np.any(np.diff(t)<=0) or F.dtype!=np.float64 or F.shape not in ((len(t),4),(len(t),6)) or signals.shape!=F.shape or y.dtype!=np.float64 or y.shape!=(len(t),) or not np.isfinite(F).all() or not np.isfinite(signals).all() or np.any((F<0)|(F>1)) or not np.isin(y,[0.,1.]).all():raise ValueError('invalid ranking inputs')
 if clock.dtype!=np.int64 or clock.ndim!=1 or np.any(np.diff(clock)<=0) or q.dtype!=np.float64 or q.shape!=(len(clock),6) or not np.isfinite(q).all() or np.any((q<0)|(q>1)) or not np.allclose(q.sum(axis=1),1.,rtol=0,atol=1e-12):raise ValueError('invalid posterior inputs')
 b=training5b.bounds(fold);parts=('B_validation',) if window=='short' else ('B_fit','B_validation');allowed=np.zeros(len(t),bool)
 for part in parts:
  lo,hi=b[part];allowed|=(t>=lo)&(t+training5b.PURGE<hi)
 if not allowed.all():raise ValueError('ranking includes non-B or unpurged origins')
 pos=np.searchsorted(clock,t)
 if np.any(pos>=len(clock)) or not np.array_equal(clock[pos],t):raise ValueError('posterior timestamp mismatch')
 wq=q[pos];p=np.clip(F,1e-12,1-1e-12);loss=-(y[:,None]*np.log(p)+(1-y[:,None])*np.log1p(-p));days=t//86400000;unique,inv=np.unique(days,return_inverse=True);rows=[]
 def support(w):
  mass=float(w.sum());sq=float(w@w);kish=mass*mass/sq if sq>0 else 0.;upper=float(w[y==1].sum());lower=float(w[y==0].sum());active_days=int(np.count_nonzero(np.bincount(inv,weights=w,minlength=len(unique))>=1.));return {'mass':mass,'kish':kish,'upper_mass':upper,'lower_mass':lower,'unique_days':len(unique),'active_days':active_days,'supported':bool(mass>=100 and kish>=100 and upper>=20 and lower>=20 and active_days>=10)}
 for k in range(6):
  w=wq[:,k];sup=support(w);mass=sup['mass'];scores=np.array([np.sum(w*loss[:,j])/mass for j in range(F.shape[1])]) if mass>0 else np.full(F.shape[1],np.nan);order=np.argsort(scores,kind='stable') if mass>0 else np.arange(F.shape[1]);ties=np.flatnonzero(scores==scores[order[0]]).tolist() if mass>0 else []
  rows.append({'state':k,**sup,'log_loss':[float(v) if np.isfinite(v) else None for v in scores],'ranking':[int(v+1) for v in order],'selected_expert':int(order[0]+1) if sup['supported'] else None,'equal_tie_winner_ids':[int(v+1) for v in ties],'fractional_tie_credit':[(1./len(ties) if j in ties else 0.) for j in range(F.shape[1])] if ties else None,'fallback':'equal_weights' if not sup['supported'] else None,'active_support':[support(w*(signals[:,j]!=0)) for j in range(F.shape[1])]})
 h=hashlib.sha256()
 for a in (t,F,y,signals,wq):
  a=np.ascontiguousarray(a);h.update(str(a.dtype).encode());h.update(json.dumps(a.shape).encode());h.update(memoryview(a).cast('B'))
 unique_forecasts=len({np.ascontiguousarray(F[:,j]).tobytes() for j in range(F.shape[1])})
 return {'scope':'purged_B_validation' if window=='short' else 'purged_B_fit_union_validation','fold':fold,'input_sha256':h.hexdigest(),'unique_forecasts':unique_forecasts,'rows':rows}
