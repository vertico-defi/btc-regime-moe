"""Deterministic simplex mixture fit on frozen signed expert likelihoods."""
import numpy as np
from scipy.optimize import minimize

def fit_constant(expert_logits,target):
 z=np.asarray(expert_logits,dtype=np.float64);y=np.asarray(target,dtype=np.float64)
 if z.ndim!=2 or z.shape[1]!=4 or y.shape!=(len(z),) or not len(z) or not np.isfinite(z).all() or not np.isin(y,[0.,1.]).all():raise ValueError('invalid bank or target')
 # log(sigmoid(signed logit)) avoids cancellation for confident experts.
 signed=(2*y[:,None]-1)*z;likelihood=np.exp(-np.logaddexp(0.,-signed));tiny=np.finfo(np.float64).tiny
 def value(w):return float(-np.log(np.maximum(likelihood@w,tiny)).mean())
 def grad(w):return -np.mean(likelihood/np.maximum((likelihood@w)[:,None],tiny),axis=0)
 uniform=np.full(4,.25);rank=int(np.linalg.matrix_rank(likelihood-likelihood[:,[0]]));identical=all(np.array_equal(z[:,0],z[:,j]) for j in (1,2,3))
 if identical:return {'weights':uniform,'objective':value(uniform),'simplex_gap':0.,'identified':False,'rank':rank,'reason':'identical expert columns'}
 constraints={'type':'eq','fun':lambda w:np.sum(w)-1,'jac':lambda w:np.ones(4)}
 def solve(start):return minimize(value,start,jac=grad,method='SLSQP',bounds=[(0.,1.)]*4,constraints=constraints,options={'ftol':1e-14,'maxiter':5000})
 def checked(result):
  w=np.maximum(np.asarray(result.x,dtype=float),0.)
  if not np.isfinite(w).all() or w.sum()==0:return None
  w/=w.sum();pending=set(range(4))
  while pending:
   i=min(pending);same=[j for j in sorted(pending) if np.array_equal(z[:,i],z[:,j])];mass=w[same].sum();w[same]=mass/len(same);pending.difference_update(same)
  gap=float(w@grad(w)-np.min(grad(w)));val=value(w);bench=min([value(uniform)]+[value(x) for x in np.eye(4)])
  if abs(w.sum()-1)>1e-10 or (w<0).any() or val>bench+1e-9 or gap>1e-7:return None
  return w,val,gap
 first=solve(uniform);answer=checked(first);attempts=1
 if answer is None:
  # Equivalent convex solves from fixed deterministic vertices, never a search over a scientific model.
  for start in np.eye(4):
   attempts+=1;candidate=checked(solve(start))
   if candidate is not None and (answer is None or candidate[1]<answer[1]):answer=candidate
 if answer is None:raise ArithmeticError('simplex fit failed objective or KKT verification after deterministic solver retries')
 w,val,gap=answer
 return {'weights':w,'objective':val,'simplex_gap':gap,'identified':rank==3,'rank':rank,'solver_attempts':attempts,'reason':None if rank==3 else 'rank deficient or potentially nonunique'}
