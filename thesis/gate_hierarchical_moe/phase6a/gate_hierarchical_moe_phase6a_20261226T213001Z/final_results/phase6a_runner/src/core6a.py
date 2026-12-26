"""Phase 6A deterministic weighted gains and fixed-regime probability rules.

This module is a partial implementation; it is not a production pipeline.
"""
import numpy as np


def sigmoid(z):
 z=np.asarray(z,dtype=np.float64)
 if not np.all(np.isfinite(z)):raise ValueError('nonfinite logits')
 return np.exp(-np.logaddexp(0.,-z))


def support(timestamp,signal,y,weights,opportunity,scale_supported=True):
 t=np.asarray(timestamp,dtype=np.int64);s=np.asarray(signal,dtype=np.float64);y=np.asarray(y,dtype=np.float64);u=np.asarray(weights,dtype=np.float64);eligible=np.asarray(opportunity,dtype=bool)
 if t.ndim!=1 or any(a.shape!=t.shape for a in (s,y,u,eligible)) or np.any(np.diff(t)<=0) or not np.isfinite(s).all() or not np.isfinite(u).all() or np.any(u<0) or not np.isin(y,[0.,1.]).all():raise ValueError('invalid support input')
 if np.any((s==0)&(u!=0)) or np.any(eligible&(s==0)):raise ValueError('inactive signal has weight')
 m=float(np.sum(u,dtype=np.float64));sumsq=float(np.sum(u*u,dtype=np.float64));kish=m*m/sumsq if sumsq else 0.;positive=float(np.sum(u*y,dtype=np.float64));negative=float(np.sum(u*(1-y),dtype=np.float64));days,inv=np.unique(t//86400000,return_inverse=True);mass=np.bincount(inv,weights=u,minlength=len(days));qualifying=int(np.count_nonzero(mass>=1));date_sumsq=float(np.sum(mass*mass,dtype=np.float64));effective_dates=m*m/date_sumsq if date_sumsq else 0.;last=None;nonoverlap=0
 for ts in t[eligible]:
  if last is None or int(ts)>last+600200:last=int(ts);nonoverlap+=1
 failures=[]
 for name,ok in (('scale',scale_supported),('mass',m>=100),('kish',kish>=100),('upper',positive>=20),('lower',negative>=20),('dates',qualifying>=10),('nonoverlap',nonoverlap>=20)):
  if not ok:failures.append(name)
 return {'supported':not failures,'failures':failures,'mass':m,'kish':kish,'upper_mass':positive,'lower_mass':negative,'active_rows':int(np.count_nonzero(s)),'weighted_dates':qualifying,'effective_dates':effective_dates,'nonoverlap':nonoverlap,'largest_date_share':float(np.max(mass)/m) if m else 0.}


def gain(x,y,u):
 x=np.asarray(x,dtype=np.float64);y=np.asarray(y,dtype=np.float64);u=np.asarray(u,dtype=np.float64)
 if x.ndim!=1 or y.shape!=x.shape or u.shape!=x.shape or not np.isfinite(x).all() or not np.isfinite(u).all() or np.any(u<0) or not np.isin(y,[0.,1.]).all():raise ValueError('invalid likelihood input')
 m=float(np.sum(u,dtype=np.float64))
 if m<=0:raise ValueError('unsupported gain')
 def derivative(g):return float(np.sum(u*x*(sigmoid(g*x)-y),dtype=np.float64)/m+.001*g)
 d0,d2=derivative(0.),derivative(2.)
 if d0>=0:g=0.
 elif d2<=0:g=2.
 else:
  lo,hi=0.,2.
  for _ in range(64):
   mid=(lo+hi)*.5
   if derivative(mid)<0:lo=mid
   else:hi=mid
  g=(lo+hi)*.5
 d=derivative(g)
 if (g==0 and d<0) or (g==2 and d>0) or (0<g<2 and abs(d)>1e-10):raise ArithmeticError('gain derivative')
 obj=float(np.sum(u*(np.logaddexp(0.,g*x)-y*g*x),dtype=np.float64)/m+.0005*g*g)
 return {'gain':g,'objective':obj,'derivative_at_0':d0,'derivative_at_2':d2,'derivative':d}


def alpha(prob,y):
 p=np.asarray(prob,dtype=np.float64);y=np.asarray(y,dtype=np.float64)
 if p.ndim!=1 or y.shape!=p.shape or not np.isfinite(p).all() or np.any((p<0)|(p>1)) or not np.isin(y,[0.,1.]).all():raise ValueError('invalid alpha data')
 d=p-.5
 if not len(p) or np.all(d==0):return {'alpha':1.,'reason':'empty_or_neutral'}
 def der(a):
  r=.5+a*d
  with np.errstate(divide='ignore',invalid='ignore'):
   x=np.where(y==1,-d/r,d/(1-r))
  return float(np.mean(x))
 d0,d1=der(0.),der(1.)
 if d0>=0:a=0.
 elif d1<=0:a=1.
 else:
  lo,hi=0.,1.
  for _ in range(64):
   mid=(lo+hi)*.5
   if der(mid)<0:lo=mid
   else:hi=mid
  a=(lo+hi)*.5
 return {'alpha':a,'reason':'bounded_optimum','derivative_at_0':d0,'derivative_at_1':d1,'derivative':der(a)}


def predict(x,q,g):
 x=np.asarray(x,dtype=np.float64);q=np.asarray(q,dtype=np.float64);g=np.asarray(g,dtype=np.float64)
 if x.ndim!=2 or x.shape[1]!=6 or q.shape!=(len(x),6) or g.shape!=(6,6) or not np.isfinite(x).all() or not np.isfinite(q).all() or not np.isfinite(g).all() or np.any(q<0) or np.any((g<0)|(g>2)) or np.any(np.abs(np.sum(q,axis=1)-1)>1e-12):raise ValueError('invalid state/head inputs')
 v=sigmoid(x[:,:,None]*g[None,:,:]);heads=.5+np.sum(q[:,None,:]*(v-.5),axis=2);p=.5+np.sum(heads-.5,axis=1)/6.
 # Identical state gains have identical predictions; copy rather than
 # accumulating posterior roundoff, preserving exact fallback parity.
 same=np.all(g==g[:,0,None],axis=1)
 if np.any(same):heads[:,same]=v[:,same,0]
 heads[x==0]=.5;p=.5+np.sum(heads-.5,axis=1)/6.;p[np.all(x==0,axis=1)]=.5
 return heads,p


def joint(b,p):
 b=np.asarray(b,dtype=np.float64);p=np.asarray(p,dtype=np.float64)
 if b.shape!=p.shape or not np.isfinite(b).all() or not np.isfinite(p).all() or np.any((b<0)|(b>1)|(p<0)|(p>1)):raise ValueError('invalid probabilities')
 out=np.stack((b*p,b*(1-p),1-b),axis=-1)
 if np.any(np.abs(out.sum(axis=-1)-1)>1e-12):raise ArithmeticError('simplex')
 return out


def fit_bank(timestamp,signal,normalized,labels,q,scale_supported):
 """Fit registered W-only gains; caller supplies independently purged hit rows."""
 t=np.asarray(timestamp,dtype=np.int64);s=np.asarray(signal,dtype=np.float64);x=np.asarray(normalized,dtype=np.float64);y=np.asarray(labels,dtype=np.float64);q=np.asarray(q,dtype=np.float64);enabled=np.asarray(scale_supported,dtype=bool)
 if x.shape!=s.shape or not np.isfinite(x).all() or np.any(np.sign(s)!=np.sign(x)) or np.any(abs(x)>3) or s.shape!=(len(t),6) or q.shape!=(len(t),6) or y.shape!=(len(t),) or enabled.shape!=(6,) or np.any(np.diff(t)<=0) or not np.isfinite(s).all() or not np.isfinite(q).all() or np.any(q<0) or np.any(abs(q.sum(axis=1)-1)>1e-12):raise ValueError('invalid fit bank inputs')
 assigned=np.argmax(q,axis=1);global_g=np.zeros(6);hard=np.zeros((6,6));soft=np.zeros((6,6));pooled=np.zeros((6,6));rho=np.zeros((6,6));records=[]
 for j in range(6):
  active=s[:,j]!=0;u=active.astype(np.float64);global_support=support(t,s[:,j],y,u,active,bool(enabled[j]));fit=gain(x[:,j],y,u) if global_support['supported'] else None
  global_g[j]=fit['gain'] if fit else 0.;records.append({'expert':j+1,'state':None,'kind':'G','support':global_support,'fit':fit,'reason':'supported' if fit else 'global_unsupported'})
  for k in range(6):
   for kind in ('H','S'):
    membership=(assigned==k).astype(np.float64) if kind=='H' else q[:,k];w=u*membership;opportunity=active&((assigned==k) if kind=='H' else (q[:,k]>=1/6));sup=support(t,s[:,j],y,w,opportunity,bool(enabled[j]));actual=gain(x[:,j],y,w) if global_support['supported'] and sup['supported'] else None
    value=actual['gain'] if actual else global_g[j];reason='supported' if actual else ('global_unsupported' if not global_support['supported'] else 'local_unsupported')
    if kind=='H':hard[j,k]=value
    else:
     soft[j,k]=value;rho[j,k]=sup['effective_dates']/(sup['effective_dates']+30.) if actual else 0.;pooled[j,k]=global_g[j]+rho[j,k]*(value-global_g[j])
    records.append({'expert':j+1,'state':k,'kind':kind,'support':sup,'fit':actual,'reason':reason})
 if np.any((global_g<0)|(global_g>2)) or np.any((pooled<np.minimum(soft,global_g[:,None])-1e-15)|(pooled>np.maximum(soft,global_g[:,None])+1e-15)):raise ArithmeticError('pooling constraint')
 return {'global':global_g,'hard':hard,'soft':soft,'pooled':pooled,'rho':rho,'records':records}


def predict_batched(signal,scales,q,gains,batch_size=32768):
 s=np.asarray(signal,dtype=np.float64);sc=np.asarray(scales,dtype=np.float64);q=np.asarray(q,dtype=np.float64)
 if s.ndim!=2 or s.shape[1]!=6 or sc.shape!=(6,) or q.shape!=(len(s),6) or not np.isfinite(s).all() or not np.isfinite(sc).all() or np.any(sc<=0) or not isinstance(batch_size,int) or batch_size<1:raise ValueError('invalid prediction inputs')
 h=np.empty_like(s);p=np.empty(len(s),dtype=np.float64)
 for start in range(0,len(s),batch_size):
  end=min(start+batch_size,len(s));h[start:end],p[start:end]=predict(np.clip(s[start:end]/sc,-3,3),q[start:end],gains)
 return h,p


def global_heads(signal,scales,gains):
 s=np.asarray(signal,dtype=np.float64);sc=np.asarray(scales,dtype=np.float64);g=np.asarray(gains,dtype=np.float64)
 if s.ndim!=2 or s.shape[1]!=6 or sc.shape!=(6,) or g.shape!=(6,) or not np.isfinite(s).all() or not np.isfinite(sc).all() or not np.isfinite(g).all() or np.any(sc<=0) or np.any((g<0)|(g>2)):raise ValueError('invalid global inputs')
 h=sigmoid(np.clip(s/sc,-3,3)*g);h[s==0]=.5;p=.5+np.sum(h-.5,axis=1)/6;p[np.all(h==.5,axis=1)]=.5
 return h,p


def shrink(p,coefficient):
 p=np.asarray(p,dtype=np.float64)
 if not np.isfinite(p).all() or np.any((p<0)|(p>1)) or not np.isfinite(coefficient) or not 0<=coefficient<=1:raise ValueError('invalid confidence shrinkage')
 if coefficient==0:return np.full_like(p,.5)
 if coefficient==1:return p.copy()
 return .5+coefficient*(p-.5)
