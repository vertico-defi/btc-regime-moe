"""Deterministic six-state HMM primitives; caller supplies guarded build and clocks."""
import ctypes
from pathlib import Path
import numpy as np

def initial(r):
 grids=([(v,m) for v in (-.7,.7) for m in (-1.,0.,1.)],[(v,m) for v in (-1.,0.,1.) for m in (-.7,.7)],[(v,m) for v in (-.5,.5) for m in (-1.25,0.,1.25)])
 if r not in (0,1,2):raise ValueError('invalid fixed start')
 stay=(.93,.93,.75)[r]; P=np.full((6,6),(1.-stay)/5.);np.fill_diagonal(P,stay)
 return np.full(6,1./6),P,np.asarray(grids[r],dtype=np.float64),np.ones((6,2))

def validate(t,z,theta):
 t=np.asarray(t);z=np.asarray(z,dtype=np.float64)
 if t.dtype!=np.int64 or t.ndim!=1 or not t.size or z.shape!=(len(t),2) or not np.isfinite(z).all() or np.any(t%60000) or np.any(np.diff(t)<=0):raise ValueError('invalid clock or observations')
 if len(theta)!=4:raise ValueError('parameter arity')
 pi,P,mu,var=(np.asarray(a,dtype=np.float64) for a in theta)
 if pi.shape!=(6,) or P.shape!=(6,6) or mu.shape!=(6,2) or var.shape!=(6,2) or not all(np.isfinite(a).all() for a in (pi,P,mu,var)) or np.any(pi<=0) or np.any(P<=0) or np.any(var<=0) or abs(pi.sum()-1)>1e-12 or np.max(abs(P.sum(axis=1)-1))>1e-12:raise ValueError('invalid HMM parameters')
 return np.ascontiguousarray(t),np.ascontiguousarray(z),tuple(np.ascontiguousarray(a) for a in (pi,P,mu,var))

def _library(path):
 path=Path(path).resolve(strict=True);lib=ctypes.CDLL(str(path));p=ctypes.c_void_p
 lib.filter5a.argtypes=[ctypes.c_size_t]+[p]*9+[ctypes.c_int,ctypes.c_int64,p];lib.filter5a.restype=ctypes.c_int
 lib.smooth5a.argtypes=[ctypes.c_size_t]+[p]*5;lib.smooth5a.restype=ctypes.c_int
 return lib

def _ptr(x):return ctypes.c_void_p(x.ctypes.data)

def forward(t,z,theta,library,previous=None,last_timestamp=None):
 t,z,theta=validate(t,z,theta);q=np.empty((len(t),6));scores=np.empty(len(t));reset=np.empty(len(t),dtype=np.uint8)
 if (previous is None)!=(last_timestamp is None):raise ValueError('incomplete continuation state')
 if previous is None:previous=np.zeros(6,dtype=np.float64);last_timestamp=0;has_previous=0
 else:
  previous=np.ascontiguousarray(previous,dtype=np.float64);has_previous=1
  if previous.shape!=(6,) or not np.isfinite(previous).all() or np.any(previous<0) or abs(previous.sum()-1)>1e-12 or int(last_timestamp)!=last_timestamp or int(last_timestamp)%60000 or int(last_timestamp)>=int(t[0]):raise ValueError('invalid continuation state')
 code=_library(library).filter5a(len(t),*map(_ptr,(t,z,*theta,q,scores,reset)),has_previous,int(last_timestamp),_ptr(previous))
 if code or not np.isfinite(q).all() or not np.isfinite(scores).all() or np.max(np.abs(q.sum(1)-1))>1e-12:raise ArithmeticError('HMM filter failure '+str(code))
 return q,scores,reset.astype(bool)

def em_step(t,z,theta,library,return_diagnostics=False):
 t,z,theta=validate(t,z,theta);q,_,reset=forward(t,z,theta,library);g=np.empty_like(q);counts=np.empty((6,6)); reset=np.ascontiguousarray(reset,dtype=np.uint8)
 code=_library(library).smooth5a(len(t),*map(_ptr,(q,theta[1],reset,g,counts)))
 if code:raise ArithmeticError('HMM smoother failure '+str(code))
 mass=g.sum(0)
 if np.any(mass<=0) or not np.isfinite(mass).all():raise ArithmeticError('zero state mass')
 pi=g[reset.astype(bool)].sum(0)+.001;counts+=.001;mean=(g.T@z)/mass[:,None]
 var=np.array([g[:,j]@((z-mean[j])**2)/mass[j] for j in range(6)])
 result=(pi/pi.sum(),counts/counts.sum(1,keepdims=True),mean,np.maximum(var,.0025))
 if return_diagnostics:return result,{'state_mass':mass.tolist(),'floored_variances':int(np.count_nonzero(var<.0025))}
 return result

def objective(t,z,theta,library):
 _,s,_=forward(t,z,theta,library);pi,P,_,_=theta
 return float((s.sum()+.001*(np.log(pi).sum()+np.log(P).sum()))/len(t))
