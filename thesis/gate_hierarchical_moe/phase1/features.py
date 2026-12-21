"""Causal 31-minute midpoint features on exact 100-ms grid slots."""
import numpy as np
EPS=1e-8

def feature_chunk(midpoint, decision_slots, eligible):
 decision_slots=np.asarray(decision_slots,dtype=np.int64);eligible=np.asarray(eligible,dtype=bool)
 if decision_slots.shape!=eligible.shape:raise ValueError('shape mismatch')
 if len(decision_slots)>1 and np.any(np.diff(decision_slots)<=0):raise ValueError('duplicate or unordered decisions')
 out=np.full((len(decision_slots),3),np.nan,dtype=np.float64)
 good=np.flatnonzero(eligible)
 for start in range(0,len(good),8192):
  idx=good[start:start+8192]; offsets=decision_slots[idx,None]-600*np.arange(30,-1,-1)[None,:]
  if np.any(offsets<0) or np.any(offsets>=len(midpoint)):raise ValueError('slot outside source')
  prices=np.asarray(midpoint[offsets],dtype=np.float64)
  if not np.all(np.isfinite(prices)&(prices>0)):raise ValueError('eligible window has invalid minute endpoints')
  log=np.log(prices);returns=np.diff(log,axis=1);s=returns.std(axis=1,ddof=0);scale=np.maximum(s,EPS)
  trend=(log[:,-1]-log[:,-6])/(np.sqrt(5)*scale)
  previous=log[:,:-1];z=(log[:,-1]-previous.mean(axis=1))/np.maximum(previous.std(axis=1,ddof=0),EPS)
  out[idx,0]=np.log(scale);out[idx,1]=trend;out[idx,2]=z
 return out

def context(raw, mean, scale):
 raw=np.asarray(raw,dtype=np.float64);mean=np.asarray(mean,dtype=np.float64);scale=np.maximum(np.asarray(scale,dtype=np.float64),EPS)
 return (np.column_stack((raw[:,0],np.abs(raw[:,1]),np.abs(raw[:,2])))-mean)/scale
