"""Constrained scalar and two-coefficient logistic estimates."""
import numpy as np
from scipy.special import expit
from scipy.optimize import brentq,minimize
EPS=1e-12

def losses(p,y):
 p=np.asarray(p,float);y=np.asarray(y,float);q=np.clip(p,EPS,1-EPS);return -(y*np.log(q)+(1-y)*np.log1p(-q))
def gain(x,y):
 x=np.asarray(x,float);y=np.asarray(y,float)
 if not len(y) or len(np.unique(y))<2:return {'gain':None,'status':'empty_or_missing_class','gradient_zero':None}
 m=(2*y-1)*x
 if np.all(m>=0) and np.any(m>0):return {'gain':None,'status':'separation','gradient_zero':float(np.mean((.5-y)*x))}
 if np.max(abs(x))<1e-14:return {'gain':0.,'status':'flat_nonidentified','gradient_zero':0.}
 def grad(g):return float(np.mean((expit(g*x)-y)*x))
 z=grad(0.)
 if z>=0:return {'gain':0.,'status':'boundary_zero','gradient_zero':z,'gradient_opt':z}
 hi=1.
 while grad(hi)<0 and hi<1e6:hi*=2
 if grad(hi)<0:return {'gain':None,'status':'unbracketed','gradient_zero':z}
 v=float(brentq(grad,0,hi,xtol=1e-12));return {'gain':v,'status':'interior','gradient_zero':z,'gradient_opt':grad(v)}
def separable_two(x,z,y):
 a=(2*y-1)*x;b=(2*y-1)*z
 # Feasible directions have h>=0,g>=0. For h>0 set h=1 and solve interval of g/h.
 if np.all(b>=0) and np.any(b>0):return True
 if np.any((b==0)&(a<0)):return False
 low=max(0.,float(np.max(-a[b>0]/b[b>0])) if np.any(b>0) else 0.)
 high=float(np.min(-a[b<0]/b[b<0])) if np.any(b<0) else np.inf
 if low>high+1e-12:return False
 for ratio in (low, (low+high)/2 if np.isfinite(high) else low+1):
  margin=a+ratio*b
  if np.min(margin)>=-1e-10 and np.max(margin)>1e-10:return True
 return False

def joint(T,Z,y,p0gain):
 T=np.asarray(T,float);Z=np.asarray(Z,float);y=np.asarray(y,float);X=np.column_stack((T,-Z))
 if not len(y) or len(np.unique(y))<2:return {'h':None,'g':None,'status':'empty_or_missing_class','rank':0}
 rank=int(np.linalg.matrix_rank(X,tol=1e-12))
 if separable_two(T,-Z,y):return {'h':None,'g':None,'status':'separation','rank':rank}
 def objective(v):
  x=X@v;return float(np.mean(np.logaddexp(0,x)-y*x))
 def grad(v):return X.T@(expit(X@v)-y)/len(y)
 trend=gain(T,y);rev=gain(-Z,y);candidates=[np.array([0.,0.])]
 if trend['gain'] is not None:candidates.append(np.array([trend['gain'],0.]))
 if rev['gain'] is not None:candidates.append(np.array([0.,rev['gain']]))
 sol=minimize(objective,[max(p0gain,1e-5),.01],jac=grad,method='L-BFGS-B',bounds=[(0,None),(0,None)],options={'ftol':1e-14,'gtol':1e-10,'maxiter':1000,'maxls':50})
 if sol.success and np.isfinite(sol.fun):candidates.append(sol.x)
 v=min(candidates,key=objective);g=grad(v);kkt=all(abs(g[i])<1e-6 if v[i]>1e-7 else g[i]>=-1e-6 for i in range(2));return {'h':float(v[0]),'g':float(v[1]),'loss':objective(v),'gradient_h':float(g[0]),'gradient_g':float(g[1]),'P0_one_sided_g':float(np.mean((y-expit(p0gain*T))*Z)),'status':('identified' if rank==2 else 'rank_deficient') if kkt else 'failed_kkt','rank':rank,'solver_success':bool(sol.success),'solver_message':str(sol.message)}
