"""Exact causal posterior joins to authenticated Phase 4A B1 inputs."""
from dataclasses import dataclass
import numpy as np
import gate_bridge5a

@dataclass(frozen=True)
class ScoreSlice:
 t:np.ndarray;H:np.ndarray;P:np.ndarray;y:np.ndarray

@dataclass(frozen=True)
class Evaluation:
 t:np.ndarray;H:np.ndarray;P:np.ndarray;b:np.ndarray

def join(t,clock,q):
 t=np.asarray(t);clock=np.asarray(clock);q=np.asarray(q)
 if t.dtype!=np.int64 or clock.dtype!=np.int64 or t.ndim!=1 or clock.ndim!=1 or not len(t) or not len(clock) or q.dtype!=np.float64 or q.shape!=(len(clock),6) or np.any(np.diff(t)<=0) or np.any(np.diff(clock)<=0) or np.any(t>=1767225600000) or np.any(clock>=1767225600000) or not np.isfinite(q).all() or np.any(q<0) or np.any(q>1) or np.max(np.abs(q.sum(1)-1))>1e-12:raise ValueError('invalid causal posterior clock or simplex')
 ix=np.searchsorted(clock,t)
 if np.any(ix>=len(clock)) or not np.array_equal(clock[ix],t):raise ValueError('missing exact posterior timestamp')
 return q[ix]

def context(t,H,clock,q):
 H=np.asarray(H)
 if H.dtype!=np.float64 or H.shape!=(len(t),13) or not np.isfinite(H).all():raise ValueError('invalid inherited X1 context')
 out=np.column_stack((H,join(t,clock,q)))
 if out.shape!=(len(t),19):raise ValueError('invalid HMM gate width')
 return np.ascontiguousarray(out)

def training(parent_slices,clock,q):
 if set(parent_slices)!={'B_fit','B_validation','C'}:raise ValueError('incomplete supervised slices')
 result={}
 for name,p in parent_slices.items():
  H=context(p.t,p.H,clock,q)
  if name=='C':result[name]=ScoreSlice(p.t,H,p.P,p.y)
  else:result[name]=gate_bridge5a.BSlice(p.t,H,p.z,p.y)
 return result

def evaluation(parent,clock,q):
 return Evaluation(parent.t,context(parent.t,parent.H,clock,q),parent.P,parent.b)
