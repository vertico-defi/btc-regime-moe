"""B-validation-only state-weighted expert ranking; no E data access."""
import hashlib,json
import numpy as np
import join5a

def rank(fold,t,P,y,clock,q):
 from datetime import datetime,timezone
 if fold not in (1,2,3):raise ValueError('invalid fold')
 t=np.asarray(t);P=np.asarray(P);y=np.asarray(y)
 if t.dtype!=np.int64 or t.ndim!=1 or P.dtype!=np.float64 or P.shape!=(len(t),4) or y.dtype!=np.float64 or y.shape!=(len(t),) or not np.isfinite(P).all() or np.any((P<0)|(P>1)) or not np.isin(y,[0.,1.]).all():raise ValueError('invalid B-validation ranking inputs')
 lo=int(datetime(2021+fold,8,1,tzinfo=timezone.utc).timestamp()*1000);hi=int(datetime(2021+fold,11,1,tzinfo=timezone.utc).timestamp()*1000);cut=lo+(hi-lo)*85//100
 if np.any(t<cut) or np.any(t+600200>=hi):raise ValueError('ranking must use only purged B-validation origins')
 weights=join5a.join(t,clock,q);p=np.clip(P,1e-12,1-1e-12);loss=-(y[:,None]*np.log(p)+(1-y[:,None])*np.log1p(-p));days=t//86400000;unique,inv=np.unique(days,return_inverse=True);rows=[]
 for k in range(6):
  w=weights[:,k];mass=float(w.sum());sq=float(np.dot(w,w));kish=mass*mass/sq if sq>0 else 0.;upper=float(w[y==1].sum());lower=float(w[y==0].sum());daily=np.bincount(inv,weights=w,minlength=len(unique));active=int(np.count_nonzero(daily>=1.))
  supported=mass>=100 and kish>=100 and upper>=20 and lower>=20 and active>=10
  scores=(w@loss/mass) if mass>0 else np.full(4,np.nan);order=np.argsort(scores,kind='stable') if mass>0 else np.arange(4)
  rows.append({'state':k,'mass':mass,'kish':kish,'upper_mass':upper,'lower_mass':lower,'unique_days':len(unique),'active_days':active,'supported':bool(supported),'log_loss':[float(v) if np.isfinite(v) else None for v in scores],'ranking':[int(v+1) for v in order],'selected_expert':int(order[0]+1) if supported else None,'fallback':'equal_weights' if not supported else None})
 digest=hashlib.sha256()
 for a in (t,P,y,weights):
  a=np.ascontiguousarray(a);digest.update(str(a.dtype).encode());digest.update(json.dumps(a.shape).encode());digest.update(memoryview(a).cast('B'))
 return {'scope':'B_validation_only','input_sha256':digest.hexdigest(),'rows':rows}
