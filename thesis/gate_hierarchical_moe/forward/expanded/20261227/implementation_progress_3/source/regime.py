"""Frozen 6A prediction and strictly causal online HMM filtering; no fitting."""
import numpy as np

def sigmoid(z):
 z=np.asarray(z,dtype=np.float64)
 if not np.isfinite(z).all():raise ValueError('nonfinite logits')
 return np.exp(-np.logaddexp(0.,-z))

def predict(signal,scale,q,fit):
 s=np.asarray(signal,dtype=np.float64);sc=np.asarray(scale,dtype=np.float64);q=np.asarray(q,dtype=np.float64)
 if s.shape!=(6,) or sc.shape!=(6,) or q.shape!=(6,) or not np.isfinite(s).all() or not np.isfinite(sc).all() or not np.isfinite(q).all() or np.any(sc<=0) or np.any(q<0) or abs(float(q.sum())-1)>1e-12:raise ValueError('invalid inputs')
 x=np.clip(s/sc,-3,3);global_g=np.asarray(fit['global'],dtype=np.float64)
 if global_g.shape!=(6,) or np.any((global_g<0)|(global_g>2)):raise ValueError('invalid global gains')
 gh=sigmoid(x*global_g);gh[s==0]=.5;gp=.5+np.sum(gh-.5)/6
 if np.all(gh==.5):gp=.5
 alpha=float(fit['alpha']['alpha'])
 if not 0<=alpha<=1:raise ValueError('invalid shrinkage')
 gc=gp if alpha==1 else (.5 if alpha==0 else .5+alpha*(gp-.5));probs=[gp,gc];heads=[gh]
 for name in ('hard','soft','pooled'):
  g=np.asarray(fit[name],dtype=np.float64)
  if g.shape!=(6,6) or not np.isfinite(g).all() or np.any((g<0)|(g>2)):raise ValueError('invalid state gains')
  v=sigmoid(x[:,None]*g);h=.5+np.sum(q[None,:]*(v-.5),axis=1);same=np.all(g==g[:,0,None],axis=1);h[same]=v[same,0];h[s==0]=.5;p=.5+np.sum(h-.5)/6
  if np.all(s==0):p=.5
  probs.append(p);heads.append(h)
 p=np.asarray(probs)
 if not np.isfinite(p).all() or np.any((p<0)|(p>1)):raise ValueError('invalid output')
 return p,np.asarray(heads)

class Filter:
 def __init__(self,pi,transition,mu,var,mean,std):
  self.pi,self.transition,self.mu,self.var,self.mean,self.std=(np.asarray(a,dtype=np.float64) for a in (pi,transition,mu,var,mean,std));self.t=None;self.q=None
  if self.pi.shape!=(6,) or self.transition.shape!=(6,6) or self.mu.shape!=(6,2) or self.var.shape!=(6,2) or self.mean.shape!=(2,) or self.std.shape!=(2,) or not all(np.isfinite(a).all() for a in (self.pi,self.transition,self.mu,self.var,self.mean,self.std)) or np.any(self.pi<0) or abs(self.pi.sum()-1)>1e-12 or np.any(self.transition<0) or np.any(abs(self.transition.sum(axis=1)-1)>1e-12) or np.any(self.var<=0) or np.any(self.std<=0):raise ValueError('invalid HMM parameters')
 def update(self,t,emission):
  if type(t) is not int or t%60000 or (self.t is not None and t<=self.t):raise ValueError('invalid minute clock')
  x=np.asarray(emission,dtype=np.float64)
  if x.shape!=(2,) or not np.isfinite(x).all():raise ValueError('invalid emission')
  reset=self.t is None or t-self.t!=60000;prior=self.pi if reset else self.q@self.transition;x=(x-self.mean)/self.std
  loge=-.5*(np.sum(np.log(2*np.pi*self.var),axis=1)+np.sum((x-self.mu)**2/self.var,axis=1))
  with np.errstate(divide='ignore'):logp=np.log(prior)+loge
  peak=np.max(logp)
  if not np.isfinite(peak):raise ValueError('zero HMM likelihood')
  q=np.exp(logp-peak);q/=q.sum();self.t=t;self.q=q
  return q.copy(),reset
