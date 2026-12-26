"""Independent causal diagonal-Gaussian HMM filtering verifier.

This component requires already authenticated, physically bounded emissions.
"""
import numpy as np


def forward(timestamp,emissions,mean,var,transition,initial):
 t=np.asarray(timestamp,dtype=np.int64);x=np.asarray(emissions,dtype=np.float64);mu=np.asarray(mean,dtype=np.float64);v=np.asarray(var,dtype=np.float64);T=np.asarray(transition,dtype=np.float64);pi=np.asarray(initial,dtype=np.float64)
 if t.ndim!=1 or np.any(np.diff(t)<=0) or x.ndim!=2 or len(x)!=len(t) or mu.shape!=(6,x.shape[1]) or v.shape!=mu.shape or T.shape!=(6,6) or pi.shape!=(6,) or not all(np.isfinite(a).all() for a in (x,mu,v,T,pi)) or np.any(v<=0) or np.any(T<0) or np.any(pi<0) or not np.allclose(T.sum(axis=1),1.,atol=1e-12,rtol=0) or abs(pi.sum()-1)>1e-12:raise ValueError('invalid filtered HMM input')
 out=np.empty((len(t),6),dtype=np.float64);constant=np.sum(np.log(2*np.pi*v),axis=1)
 for i in range(len(t)):
  prior=pi if i==0 or t[i]-t[i-1]!=60000 else out[i-1]@T
  log_emission=-.5*(constant+np.sum((x[i]-mu)**2/v,axis=1))
  with np.errstate(divide='ignore'):logp=np.log(prior)+log_emission
  peak=np.max(logp)
  if not np.isfinite(peak):raise ValueError('zero total HMM probability')
  q=np.exp(logp-peak);out[i]=q/np.sum(q)
 if not np.isfinite(out).all() or np.any(out<0) or np.any(abs(out.sum(axis=1)-1)>1e-12):raise ArithmeticError('invalid HMM output')
 return out
