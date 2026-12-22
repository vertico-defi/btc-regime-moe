"""Integer UTC Phase 2 clocks; availability of future labels never defines eligibility."""
from datetime import datetime,timezone
import numpy as np
STEP=60000
PURGE=600200
STOP=1767225600000

def utc_ms(value):
    p=datetime.fromisoformat(value.replace('Z','+00:00'))
    if p.tzinfo is None or p.utcoffset().total_seconds()!=0:raise ValueError('UTC timestamp required')
    return int(p.timestamp()*1000)

def make_parts(split):
    def bounds(name):
        a,b=map(utc_ms,split[name]);
        if a>=b or b>STOP:raise ValueError('invalid or out-of-bound interval '+name)
        return a,b
    result={}
    for key in ('A','B'):
        a,b=bounds(key);cut=a+(b-a)*85//100;result[key+'_fit']=(a,cut);result[key+'_validation']=(cut,b)
    for key in ('C','E'):result[key]=bounds(key)
    return result

def supervised_mask(t,lo,hi):
    t=np.asarray(t)
    if t.ndim!=1 or t.dtype!=np.int64 or lo>=hi or hi>STOP:raise ValueError('invalid timestamps or bound')
    return (t>=lo)&(t<hi)&(t+PURGE<hi)

def execution_guard(t,lo,hi):
    return supervised_mask(t,lo,hi)
