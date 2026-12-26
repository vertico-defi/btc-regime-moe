"""Registered half-open folds; this module never opens market observations."""
from datetime import datetime,timezone
import numpy as np
CUTOFF=1767225600000
HORIZON=600200

def utc(year,month,day):return int(datetime(year,month,day,tzinfo=timezone.utc).timestamp()*1000)

def partition(fold):
 if fold not in (1,2,3):raise ValueError('invalid fold')
 y=2022+fold;alo=utc(2022,1,1);ahi=utc(y-1,8,1);bhi=utc(y-1,11,1);cend=utc(y,1,1);eend=utc(y+1,1,1)
 return {'A_fit':(alo,alo+(ahi-alo)*85//100),'A_validation':(alo+(ahi-alo)*85//100,ahi),'B_fit':(ahi,ahi+(bhi-ahi)*85//100),'B_validation':(ahi+(bhi-ahi)*85//100,bhi),'C':(bhi,cend),'E':(cend,eend)}

def mask(timestamp,lo,hi):
 t=np.asarray(timestamp,dtype=np.int64)
 if t.ndim!=1 or np.any(np.diff(t)<=0) or np.any(t>=CUTOFF):raise ValueError('invalid, unordered or reserved timestamps')
 if not isinstance(lo,int) or not isinstance(hi,int) or lo>=hi or lo>=CUTOFF or hi>CUTOFF:raise ValueError('invalid bounded interval')
 return (t>=lo)&(t<hi-HORIZON)

def cohorts(timestamp,fold):
 ranges=partition(fold);m={k:mask(timestamp,*v) for k,v in ranges.items()};m['W']=m['A_validation']|m['B_fit']
 if np.any(m['A_validation']&m['B_fit']):raise ValueError('training split overlap')
 return m
